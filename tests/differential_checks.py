"""Run with uv run --with numpy --with pillow tests/differential_checks.py."""
import numpy as np
from differential import best,compare,edges,label,review,scan_steps

grid=np.arange(35).reshape(5,7)%3
original=edges(grid)
changed=grid.copy()
changed[:,:5]=1
other=edges(changed)
blank=edges(np.zeros_like(grid))
same=compare(original,edges(27-grid*5))
assert label(same)=='exact' and same['union']==58
assert label(compare(blank,blank))=='solid'
assert compare(blank,other)['error']==1
assert best(original,{-2:original,0:other,1:original})['offset']==1
assert best(blank,{0:blank,1:blank})['offset']==0
diff=compare(original,other)
assert review(dict(cores=[diff,diff],between=same))
assert not review(dict(cores=[same,diff],between=same))
assert not review(dict(cores=[diff,diff],between=diff))
assert not review(dict(cores=[diff,diff],between=compare(blank,blank)))
print('PASS palette, temporal alignment, solid and reference disagreement checks')


def expand(steps):
    return [pads for step in steps for count,*pads in step['moves'] for _ in range(count)]


for extra in ([],[4095]):
    steps=[dict(moves=[[3,8,0,*extra],[4,1,0,*extra]]),dict(moves=[[5,128,0,*extra]])]
    original=expand(steps)
    for first in range(1,13):
        for last in range(first,13):
            split,targets=scan_steps(steps,first,last)
            assert expand(split)==original==expand(steps)
            assert all(n>0 for s in split for n,*_ in s['moves'])
            assert [len(expand(split[:i+1])) for i in sorted(targets)]==list(range(first,last+1))
for start,end in [(0,1),(2,1),(1,13),(1,121)]:
    try:
        scan_steps(steps,start,end)
    except ValueError:
        continue
    raise AssertionError('invalid frame range accepted')
print('PASS scan boundaries, controller timelines and trailing inputs')
