"""Run with uv run --with numpy --with pillow tests/differential_checks.py."""
import numpy as np
from differential import best,compare,edges,label,review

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
