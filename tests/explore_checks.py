"""Black-box tests of exploration, replay and failure classification."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from protocol import probe


def run(folder, name, *options):
    path = folder / name
    command = [sys.executable, 'tests/explore.py', folder, '--rounds', '6',
               '--frames', '5', '--output', path, *options]
    returncode = subprocess.run(command, timeout=20, stderr=subprocess.PIPE).returncode
    assert returncode == (0 if '--retry-review' in options or '--rerecord' in options or name.endswith('-replay.jsonl') else 1)
    return [json.loads(line) for line in path.read_text().splitlines()]


def check(folder):
    rom = bytearray(probe())
    (folder/'pad.nes').write_bytes(rom)
    rom[16] = 2  # halt at the reset vector
    (folder/'jam.nes').write_bytes(rom)
    rom[16:19] = bytes.fromhex('4c 00 80')
    (folder/'spin.nes').write_bytes(rom)
    (folder/'bad.nes').write_bytes(b'invalid')
    first = run(folder, 'first.jsonl')
    assert [r['status'] for r in first] == ['ERROR', 'HALT', 'REVIEW_SOLID', 'REVIEW_SOLID']
    assert first[2]['responsive_rounds'] == 6 and first[3]['responsive_rounds'] == 0
    assert first == run(folder, 'second.jsonl')
    retry = run(folder, 'more.jsonl', '--retry-review', folder/'first.jsonl')
    assert retry == first[2:]
    for device, width in [('paddle',5), ('zapper',6), ('mat',4), ('two-pads',3), ('four-score',5)]:
        movies = run(folder, device+'.jsonl', '--retry-review', folder/'first.jsonl', '--device', device, '--start-taps', '1', '--warmup', '37')
        assert len(movies)==2
        for movie in movies:
            assert movie['steps'][0]['end']['frame'] == 37
            assert sum(bool(move[1] & 8) for step in movie['steps'] for move in step['moves']) == 1
            assert all(len(move)==width for step in movie['steps'] for move in step['moves'])
        replay = run(folder, device+'-replay.jsonl', '--replay', folder/(device+'.jsonl'))
        assert all(m['status']=='MATCH' for m in replay)
    (folder/'bad.nes').unlink()
    second = run(folder, 'replayed.jsonl', '--replay', folder/'first.jsonl')
    assert [r['status'] for r in second] == ['HALT','MATCH','MATCH']
    first[2]['steps'][3]['end']['pc'] += 1
    (folder/'changed.jsonl').write_text(json.dumps(first[2])+'\n')
    changed, = run(folder, 'detected.jsonl', '--replay', folder/'changed.jsonl')
    assert changed['status'] == 'DIVERGED' and changed['first_difference'] == 3
    fresh, = run(folder, 'fresh.jsonl', '--rerecord', folder/'changed.jsonl')
    assert fresh['status'] == 'RECORDED' and fresh['steps'] == second[1]['steps']
    verified, = run(folder, 'fresh-replay.jsonl', '--replay', folder/'fresh.jsonl')
    assert verified['status'] == 'MATCH' and verified['steps'] == fresh['steps']


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
    print('PASS repeatable input selection, isolated errors, halts, review and first divergence')
