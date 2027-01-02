"""Generate symmetric, fixed-layout Blood save/load routines from the machine structs."""
import argparse
from pathlib import Path
import re
import zlib

SRC = Path(__file__).resolve().parents[1] / 'src'
OUTPUT = SRC / 'state_fields.blood'
# Cartridge metadata is identified by the header. Rebuild derived mappings
# from registers. Audio delivery belongs to the host.
SKIP = {
    'Console': ['lxa_pinned'],  # Host policy. The snapshot header stores the active mask.
    'Board': 'pal fingerprint id sub disk eeprom v6 n163 s5b battery split_save prg nina legacy_camerica mmc3 rom_size ram_bytes code tiles name_pages'.split(),
    'Mmc5': 'ram_bytes pages backgrounds'.split(),
    # The host supplies a movie. While one is loaded, state.blood packs movie_at and movie_cycle.
    'Bus': ['paddle', 'movie', 'recording', 'movie_at', 'movie_cycle', 'accessory', 'batch', 'track_a12', 'queued', 'stable_until', 'audio_at', 'audio_due',
            # An /OE pulse spans adjacent cycles, normally within one instruction.
            'pad_port', 'pad_cycle', 'pad_data'],
    'Video': ['odd_origin', 'last_line', 'tint', 'picture_revision', 'oam_revision', 'rows', 'row_objects', 'layers', 'palette_revision', 'reused', 'kept',
              'bands', 'band_height', 'band_revision', 'changed8', 'changed16', 'pattern_revision', 'pattern_changes', 'name_changes'],
    'Synth': ['pal', 'pcm', 'audible'],
    'Registers': ['lxa_mask'],
}
SCALARS = {'u8':'byte', 'u16':'u16_le', 'u32':'u32_le', 'u64':'u64_le'}


def structs():
    result = {}
    for file in SRC.glob('*.blood'):
        for name, body in re.findall(r'^struct (\w+) \{\n(.*?)^\}', file.read_text(), re.M | re.S):
            result[name] = body
    # Append newer fields at the end of the wire layout. This keeps
    # earlier BNS2 snapshots readable by zero-extending their payload.
    for key in ('oam_row', 'frozen', 'patterns', 'halted', 'pending_mask', 'port'):
        lines = result['Video'].splitlines()
        field, = (f for f in lines if f.strip().startswith(key + ':'))
        lines.remove(field)
        result['Video'] = '\n'.join(lines)
        result['Bus'] += '\nvideo.' + field.strip()
    # The Four Score shift registers follow all previous extensions.
    lines=result['Bus'].splitlines()
    tails,=(f for f in lines if f.strip().startswith('tails:'))
    lines.remove(tails)
    result['Bus']='\n'.join([*lines,tails])
    return result


def codec():
    types = structs()
    # Cartridge-specific state follows the common payload, so existing
    # boards keep their wire format as expansion chips are added.
    extensions = {'Vrc6Sound': 'VRC6', 'Namco': 'NAMCO', 'Paddle': 'PADDLE', 'Eeprom': 'EEPROM', 'Disk': 'DISK', 'Sunsoft5b': 'SUNSOFT'}
    fields = {name: [] for name in extensions}
    schema, code = [], []
    for action in ('pack', 'unpack'):
        reading = action == 'unpack'
        pending = ['Console', *extensions]
        for name in pending:
            if reading:
                code.append(f'fn unpack_{name}(mut r: std.bytes.Reader, mut x: {name}) -> Option<()> {{')
            else:
                code.append(f'fn pack_{name}(mut w: std.bytes.Bytes, x: {name}) {{')
            for line in types[name].splitlines():
                line = line.partition('//')[0].strip()
                if not line:
                    continue
                key, spec = line.split(':', 1)
                kind = spec.partition('=')[0].replace(' ', '')
                if key in SKIP.get(name, []):
                    continue
                if not reading:
                    fields.get(name, schema).append(f'{name}.{key}:{kind}')
                target = 'x.' + key
                array = re.fullmatch(r'\[(\w+);(\d+)\]', kind)
                if array:
                    kind, length = array.groups()
                    code.append(f'    for i in 0u64..{length} {{')
                    target += '[i]'
                indent = '        ' if array else '    '
                if kind == 'Vec<u8>':
                    start = 'x.rom_size' if key == 'chr' else '0'
                    if reading:
                        stmt = f'unpack_bytes(mut r,mut {target},{start}) ?? return .None'
                    else:
                        stmt = f'w.push_bytes({target}[{start}..])'
                elif kind in types:
                    if kind not in pending:
                        pending.append(kind)
                    stmt = (f'unpack_{kind}(mut r,mut {target}) ?? return .None' if reading
                            else f'pack_{kind}(mut w,{target})')
                elif kind == 'bool':
                    stmt = (f'{target}=unpack_flag(mut r) ?? return .None' if reading
                            else f'w.push_byte(if {target} {{ 1 }} else {{ 0 }})')
                elif kind == 'f64':
                    stmt = (f'{target}=std.f64.from_bits(r.u64_le() ?? return .None)' if reading
                            else f'w.push_u64_le(std.f64.to_bits({target}))')
                elif reading:
                    get = 'u8' if kind == 'u8' else SCALARS[kind]
                    stmt = f'{target}=r.{get}() ?? return .None'
                else:
                    stmt = f'w.push_{SCALARS[kind]}({target})'
                code.append(indent + stmt)
                if array:
                    code.append('    }')
            if reading:
                code.append('    .Some(())')
            code.extend(['}', ''])
    version = zlib.crc32('\n'.join(schema).encode())
    tags = []
    for name, tag in extensions.items():
        value = zlib.crc32('\n'.join(schema + fields[name]).encode())
        tags.append(f'const {tag}_SCHEMA: u32 = 0x{value:08x}')
    return ('namespace bloodnes\n\n// Generated by tools/state_codec.py\n'
            f'const STATE_SCHEMA: u32 = 0x{version:08x}\n' + '\n'.join(tags + ['', *code]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    if parser.parse_args().check:
        if OUTPUT.read_text() != codec():
            raise SystemExit('Regenerate the snapshot codec with python3 tools/state_codec.py')
    else:
        OUTPUT.write_text(codec())
