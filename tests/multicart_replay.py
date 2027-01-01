"""Reproduce a dual-Start halt on an incomplete image and test both full board games."""
import argparse
import json
from pathlib import Path
import subprocess

from endings import cartridges, ROOT
from explore import Bloodnes, EXE

HALF = '21889fc9585844e7ca3ce63c46d5ef8898a8e18aa05f3a2784c8872f283473a5'
FULL = '8951dccb6640b48c857f321ef01c06110c5b8870f5d901dcc538ab1b8db7e2a1'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('games', type=Path)
    args = parser.parse_args()
    files = cartridges(args.games)
    if FULL not in files:
        parser.error('missing verified 512 KiB Super Spike / Nintendo World Cup cartridge')
    for key in (FULL, HALF):
        if key not in files:
            print('Incomplete image absent, skipping known halt')
            continue
        cart = files[key]
        info = subprocess.run([EXE,'info',cart], capture_output=True, check=True)
        expected = 47 if key == FULL else 4
        assert json.loads(info.stdout)['mapper'] == expected
        if key == FULL:
            assert b'incomplete' not in info.stderr
        for a,b in [(8,0),(0,8),(8,8)]:
            with Bloodnes(cart) as nes:
                result = nes.request('run', moves=[[350,0,0],[2,a,b],[900,0,0]])
            if key == HALF and a and b:
                assert result['jammed'] and result['frame']==370 and result['pc']==504
                print('Confirmed halt on incomplete image at frame 370')
            else:
                assert not result['jammed'] and result['frame']==1252
    cases = json.loads((ROOT/'tests/ntsc_play.json').read_text())
    goals = [r for r in cases if r['sha1']=='4DB565C13702AA461EE22A83F6E3E93E89A9F51B']
    assert len(goals) == 2
    for goal in goals:
        for action in ('action', 'control'):
            with Bloodnes(files[FULL]) as nes:
                result = nes.request('run', moves=goal['setup']+goal[action])
            assert not result['jammed'] and result['image_crc']==goal[action+'_crc']
        print('Matched action and control:', goal['goal'])


if __name__ == '__main__':
    main()
