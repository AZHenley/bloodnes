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
    assert returncode == (0 if '--retry-review' in options else 1)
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
    assert [r['status'] for r in first] == ['ERROR', 'HALT', 'REVIEW_STATIC', 'REVIEW_STATIC']
    assert first[2]['responsive_rounds'] == 6 and first[3]['responsive_rounds'] == 0
    assert first == run(folder, 'second.jsonl')
    retry = run(folder, 'more.jsonl', '--retry-review', folder/'first.jsonl')
    assert retry == first[2:]
    (folder/'bad.nes').unlink()
    second = run(folder, 'replayed.jsonl', '--replay', folder/'first.jsonl')
    assert [r['status'] for r in second] == ['HALT','MATCH','MATCH']
    first[2]['steps'][3]['end']['pc'] += 1
    (folder/'changed.jsonl').write_text(json.dumps(first[2])+'\n')
    changed, = run(folder, 'detected.jsonl', '--replay', folder/'changed.jsonl')
    assert changed['status'] == 'DIVERGED' and changed['first_difference'] == 3


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
    print('PASS repeatable input selection, isolated errors, halts, review and first divergence')
