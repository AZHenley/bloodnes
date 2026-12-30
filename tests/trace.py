"""Compare independent nestest golden trace at every instruction boundary."""
import re
import subprocess
import sys
from pathlib import Path

romdir = Path(sys.argv[1])
gold = (romdir/'nestest.log').read_text().splitlines()
data = subprocess.check_output(['bin/bloodnes','trace',romdir/'nestest.nes','49152',str(len(gold))],text=True)
lines = data.splitlines()
assert len(lines)==len(gold)==8991
for i,(raw,out) in enumerate(zip(gold,lines),1):
    match=re.search(r'^(....)  (..).* A:(..) X:(..) Y:(..) P:(..) SP:(..) PPU:\s*(\d+),\s*(\d+) CYC:(\d+)',raw)
    fields=match.groups()
    want=[int(s,16) for s in fields[:7]]+[int(fields[-1]),int(fields[-3]),int(fields[-2])]
    got=list(map(int,out.split()))
    assert want==got,(i,raw,want,got)
print('PASS 8,991 CPU boundaries')
