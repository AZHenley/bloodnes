# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Run with uv run tools/mcp_server.py /absolute/path/to/cartridge.zip."""
import argparse
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP, Image
from pydantic import BaseModel, ConfigDict, Field

from agent import Bloodnes

Address = Annotated[int, Field(ge=0, le=65535, strict=True)]
Byte = Annotated[int, Field(ge=0, le=255, strict=True)]
Slot = Annotated[int, Field(ge=0, le=15, strict=True)]
Watch = Annotated[list[Address], Field(max_length=128)]


class Zapper(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    x: int = Field(ge=0, le=255)
    y: int = Field(ge=0, le=240, description='Screen row or 240 for off-screen')
    trigger: bool = False


class Paddle(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    position: int = Field(ge=0, le=160, description='Knob position from left to right, center 80.')
    fire: bool = False


class Segment(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    frames: int = Field(ge=1, le=3600)
    p1: str = Field(default='', description='Join A B Select Start Up Down Left Right with +. Empty releases all.')
    p2: str = Field(default='', description='Same syntax as p1.')
    unplugged: bool = Field(default=False, description='Disconnect the second controller for this step.')
    p3: str | None = Field(default=None, description='Attach Four Score. Empty releases pad 3.')
    p4: str | None = Field(default=None, description='Attach Four Score. Empty releases pad 4.')
    mat: list[Annotated[int, Field(ge=1, le=12, strict=True)]] | None = Field(
        default=None, max_length=12, description='Port-two Power Pad sensors, side B. Empty list releases all.')
    paddle: Paddle | None = Field(default=None, description="NES Vaus controller in port two.")
    zapper: Zapper | None = Field(default=None, description='Replace pad 2 with a light gun for this step.')


class Until(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    address: Address
    value: Byte | None = Field(default=None, description='Stop on equality. Omit to stop on change.')


PathInputs = Annotated[list[Segment], Field(min_length=1, max_length=256)]


def options(watch, until):
    args = {'watch': watch or []}
    if until:
        args['until'] = [until.address, 256 if until.value is None else until.value]
    return args


def server(nes):
    mcp = FastMCP('Bloodnes', log_level='WARNING', instructions=(
        'One deterministic NES session. Use status and screen to observe, save before exploration, '
        'predict to compare actions without advancing, and run to commit a choice. '
        'Addresses and values are decimal. A jammed CPU requires reset or restore.'))
    saved = {}

    @mcp.tool()
    def status(watch: Watch | None = None) -> dict[str, Any]:
        """Read frame, clocks, CPU registers, mapper, image and RAM checksums, and watched bytes."""
        return nes.request('status', watch=watch or [])

    @mcp.tool()
    def dmc_trace(steps: Annotated[int, Field(ge=1, le=1000000, strict=True)],
                  limit: Annotated[int, Field(ge=1, le=1024, strict=True)] = 64) -> dict[str, Any]:
        """Predict DMC sample fetch, IRQ and DAC changes without advancing. Events include initial
        state and instruction boundaries, with absolute CPU cycles and next PC. Check truncated."""
        return nes.request('dmc_trace', steps=steps, limit=limit)

    @mcp.tool()
    def screen() -> Image:
        """Return the current 256 by 240 screen as PNG without advancing."""
        return Image(data=nes.image(), format='png')

    @mcp.tool()
    def run(steps: PathInputs, watch: Watch | None = None, until: Until | None = None) -> dict[str, Any]:
        """Play up to 3600 frames. Check until after each frame. Example steps [{"frames":3,"p1":"Right+A"}]."""
        return nes.run([s.model_dump() for s in steps], **options(watch, until))

    @mcp.tool()
    def sample(steps: PathInputs, watch: Watch, until: Until | None = None) -> dict[str, Any]:
        """Play and return a row of watched bytes per completed frame, plus the final report.
        Request up to 4096 bytes in total, for example 256 frames with 16 addresses."""
        if not watch or sum(s.frames for s in steps)*len(watch)>4096:
            raise ValueError('Expected 1 to 4096 sample bytes')
        end, data = nes.sample([s.model_dump() for s in steps], **options(watch, until))
        rows = [list(data[i:i+len(watch)]) for i in range(0,len(data),len(watch))]
        return {'end':end, 'rows':rows}

    @mcp.tool()
    def predict(paths: Annotated[list[PathInputs], Field(min_length=1, max_length=64)],
                watch: Watch | None = None, until: Until | None = None) -> dict[str, Any]:
        """Simulate alternatives from the current state in input order. 3600 total frames. No live changes."""
        steps = [[s.model_dump() for s in path] for path in paths]
        return {'outcomes': nes.predict(steps, **options(watch, until))}

    @mcp.tool()
    def save(slot: Slot) -> dict[str, Any]:
        """Overwrite one of 16 in-memory checkpoints. Also captures a baseline for RAM comparisons."""
        state = nes.request('save', slot=slot)
        saved[slot] = nes.ram()
        return state

    @mcp.tool()
    def restore(slot: Slot) -> dict[str, Any]:
        """Return to an occupied checkpoint. Checkpoints survive restores and reset."""
        return nes.request('restore', slot=slot)

    @mcp.tool()
    def history(frames: Annotated[int, Field(ge=0, le=600, strict=True)] | None = None) -> dict[str, Any]:
        """Inspect rewind capacity and availability. Setting capacity clears history. Zero disables it."""
        return nes.request('history', **({} if frames is None else {'frames': frames}))

    @mcp.tool()
    def rewind(frames: Annotated[int, Field(ge=1, le=600, strict=True)]) -> dict[str, Any]:
        """Undo committed frames. Enable history before running. Predictions leave history untouched."""
        return nes.request('rewind', frames=frames)

    @mcp.tool()
    def reset() -> dict[str, Any]:
        """Press the console reset button. This preserves RAM."""
        return nes.request('reset')

    @mcp.tool()
    def cpu(steps: Annotated[int, Field(ge=1, le=1000000, strict=True)], pc: Address | None = None,
            watch: Watch | None = None, until: Until | None = None) -> dict[str, Any]:
        """Step instructions or interrupt entries. Break before PC or after a memory condition."""
        args = options(watch, until)
        if pc is not None:
            args['pc'] = pc
        return nes.request('cpu', steps=steps, **args)

    @mcp.tool()
    def read(address: Address, size: Annotated[int, Field(ge=1, le=8192, strict=True)] = 1) -> dict[str, Any]:
        """Peek contiguous CPU bytes without side effects. IO register peeks return the bus latch."""
        return {'address': address, 'bytes': nes.request('read', address=address, size=size)}

    @mcp.tool()
    def ram_diff(slot: Slot, relation: Literal['changed','increased','decreased','equal'] = 'changed',
                 value: Byte | None = None, start: Annotated[int, Field(ge=0, le=2047)] = 0) -> dict[str, Any]:
        """Find unsigned byte changes since save. Optional current value filter. Resume at next_address."""
        if slot not in saved:
            raise ValueError('Empty checkpoint')
        now, old = nes.ram(), saved[slot]
        matches = []
        for i in range(start, 2048):
            if value is not None and now[i] != value:
                continue
            if {'changed': now[i]!=old[i], 'equal': now[i]==old[i],
                'increased': now[i]>old[i], 'decreased': now[i]<old[i]}[relation]:
                if len(matches)==64:
                    return {'matches': matches, 'next_address': i}
                matches.append(dict(address=i, before=old[i], after=now[i]))
        return {'matches': matches, 'next_address': None}

    @mcp.tool()
    def sprites() -> dict[str, Any]:
        """Inspect OAM entries with on-screen Y positions. Includes occluded sprites."""
        return {'sprites': nes.sprites()}

    @mcp.tool()
    def tiles(page: Annotated[int, Field(ge=0, le=3)] = 0,
              row: Annotated[int, Field(ge=0, le=29)] = 0,
              rows: Annotated[int, Field(ge=1, le=30)] = 4) -> dict[str, Any]:
        """Read tile IDs from a physical nametable page, 32 columns per row, before scrolling."""
        if row+rows>30:
            raise ValueError('Rows extend past the tile region')
        data = nes.request('nametables')
        start = page*1024 + row*32
        return {'rows': [data[i:i+32] for i in range(start,start+32*rows,32)]}

    @mcp.tool()
    def palette() -> dict[str, Any]:
        """Inspect all 32 palette addresses, including the four mirrors."""
        return {'colors': nes.request('palette')}

    return mcp


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    with Bloodnes(parser.parse_args().rom.resolve(strict=True)) as console:
        console.request('status')
        server(console).run(transport='stdio')
