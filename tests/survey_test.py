"""Exercise frame and controller-latch progress captures with a generated ROM."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT
from protocol import probe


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
        pad.write_bytes(bytes([2, 0, 0])*frames)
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
    print('Survey checkpoints, output protection, PCM, latch and timeout tests passed')


if __name__ == '__main__':
    main()
