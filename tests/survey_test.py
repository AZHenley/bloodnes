"""Exercise frame and controller-latch progress captures with a generated ROM."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT
from protocol import Bloodnes, probe


def main():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        rom, pad = root/'test.nes', root/'moves'
        rom.write_bytes(probe())
        frames = 2000
        data = bytes((0, 129, 0))*frames
        pad.write_bytes(data)
        exe = ROOT/'bin/bloodnes'

        def survey(mode, name, limit=frames, tail=0, code=0):
            target = root/name
            target.mkdir(exist_ok=True)
            result = subprocess.run([exe, 'survey', rom, mode, pad, str(limit),
                                     str(tail), target], capture_output=True, timeout=30)
            assert result.returncode == code, (name, result.stderr)
            return [json.loads(line) for line in result.stdout.splitlines()]

        trace = survey('frames', 'a', tail=900)
        assert [r['frames'] for r in trace] == [1800, 2000, 2300, 2900]
        assert [r['input_frame'] for r in trace] == [0, 2000, 2000, 2000]
        assert all(r['samples'] and not r['halt'] for r in trace)
        assert trace == survey('frames', 'b', tail=900)
        survey('frames', 'a', code=1)
        survey('frames', 'wrong', limit=frames-1, code=1)
        # A power event restarts CPU, PPU and RAM, preserving the timeline.
        pad.write_bytes(bytes(3*90))
        fresh = survey('frames', 'boot', limit=90)[-1]
        pad.write_bytes(bytes(3*90) + bytes([2,0,0]) + bytes(3*89))
        reboot = survey('frames', 'reboot', limit=180)[-1]
        for key in ('pc','ram','video'):
            assert fresh[key] == reboot[key], key
        for key in ('frames','samples','cycles'):
            assert reboot[key] == 2*fresh[key], key
        # Increment $6000 exactly once per boot and mirror it into $01.
        # A battery keeps this byte across boots, volatile RAM does not.
        from zlib import crc32
        for battery in (0, 2):
            image = bytearray(probe())
            image[6] = battery
            code = bytes.fromhex('ee 00 60 ad 00 60 85 01 4c 08 80')
            image[16:16+len(code)] = code
            rom.write_bytes(image)
            cold = survey('frames', 'battery'+str(battery), limit=180)[-1]
            assert cold['ram'] == crc32(bytes([0, 2 if battery else 1])+bytes(2046))
        rom.write_bytes(probe())
        pad.write_bytes(bytes([3, 0, 0])*frames)
        survey('frames', 'bad', code=1)
        pad.write_bytes(bytes((129, 0))*frames)
        expected = json.loads(subprocess.check_output([exe, 'run', rom, str(frames),
                                                      root/'end.png', pad]))
        for key in ('frames', 'cycles', 'pc', 'video', 'ram', 'halt'):
            assert expected[key] == trace[1][key], key
        assert (root/'end.png').read_bytes() == (root/'a/2000.png').read_bytes()
        result = json.loads(subprocess.check_output([exe, 'bench', rom, pad],
                            env=dict(os.environ, BLOODNES_BENCH_PCM='1')))
        assert result['pcm_hash'] == trace[1]['pcm']
        assert result['samples'] == trace[1]['samples']
        polls = root/'latches'
        raw = json.loads(subprocess.check_output([exe, 'latches', rom, pad, polls]))
        pad.write_bytes(polls.read_bytes())
        other = survey('polls', 'polls', tail=10)
        assert other[-1]['polls'] == raw['polls']
        assert other[-1]['input_frame'] == raw['input_frame']
        assert other[-2]['video'] == raw['video']
        assert other[-2]['ram'] == raw['ram']
        short = survey('polls', 'timeout', limit=1, code=2)
        assert short[-1]['input_frame'] == 0 and short[-1]['frames'] == 1
        # Read sixteen bits per port to include the two extra controllers.
        rom.write_bytes(probe().replace(bytes.fromhex('a2 08 ad 16 40'),
                                        bytes.fromhex('a2 10 ad 16 40')))
        pad.write_bytes(bytes([0, 8, 1, 16, 128])*120)
        events = survey('four-score', 'four-score', limit=120, tail=50)
        with Bloodnes(rom) as nes:
            active = nes.run([dict(frames=120, p1='Start', p2='A', p3='Up', p4='Right')])
            assert nes.ram()[1:3] == bytes([16, 128])
            idle = nes.run([dict(frames=50, p3='', p4='')])
            assert nes.ram()[1:3] == bytes(2)
        assert [s['ram'] for s in events] == [active['memory_crc'], idle['memory_crc']]
        # Read the accessory bits directly from $4017 into RAM. Compare
        # survey to the agent path during input and after neutral release.
        rom.write_bytes(probe().replace(bytes.fromhex('ad 17 40 4a 66 02'),
                                        bytes.fromhex('ad 17 40 85 02 ea')))
        for mode, row, on, off in (
            ('mat', [0, 8, 64, 8], dict(mat=[7, 12]), dict(mat=[])),
            ('zapper', [0, 8, 120, 88, 1],
             dict(zapper=dict(x=120, y=88, trigger=True)),
             dict(zapper=dict(x=0, y=240, trigger=False))),
        ):
            pad.write_bytes(bytes(row)*120)
            events = survey(mode, mode, limit=120, tail=50)
            with Bloodnes(rom) as nes:
                active = nes.run([dict(frames=120, p1='Start', **on)])
                idle = nes.run([dict(frames=50, **off)])
            assert [s['ram'] for s in events] == [active['memory_crc'], idle['memory_crc']]
            assert [s['video'] for s in events] == [active['image_crc'], idle['image_crc']]
        for i, (mode, row) in enumerate([
                ('mat', [0, 0, 0, 16]), ('zapper', [0, 0, 0, 241, 0]),
                ('zapper', [0, 0, 0, 0, 2]), ('mat', [0, 0, 0])]):
            pad.write_bytes(bytes(row))
            survey(mode, 'invalid'+str(i), limit=1, code=1)
    print('Survey checkpoints, power cycles, battery retention, output protection, PCM, latch, Four Score, Power Pad, Zapper and timeout tests passed')


if __name__ == '__main__':
    main()
