"""NTSC controller checks for the pinned read_joy3 and dma_sync_test_v2 fixtures.

Sources and expected behavior:
https://github.com/perilsensitive/nes_test_roms/tree/3eab7a917dda3638ee851021917f6395a0fb949c/read_joy3/source
https://github.com/perilsensitive/nes_test_roms/blob/3eab7a917dda3638ee851021917f6395a0fb949c/dma_sync_test_v2/dma_sync_test.asm
"""
import json
import os
import subprocess

PROBES={
    'e59de3d542043acd1dbca1e499ea9987b581f8be168ba88603e6e90826f87cf9':'thorough_test',
    '15f53317fd2adf8454256fdafb4ea6c5fb27940166adcdadd17e9e6fb94fdfac':'test_buttons',
    'f3e54f9a760880c6cb2e7cd2d87a11d21193de33e4ec06ca1e11df6df0829702':'dma_sync_test',
}


def commands(kind,frames):
    yield dict(op='run',moves=[[frames,0,0]])
    if kind=='thorough_test':
        yield dict(op='nametables')
        return
    yield dict(op='save',slot=0)
    if kind=='test_buttons':
        # Reject B at the A prompt. Repeat with every correct button and
        # give the cartridge enough neutral frames for its 50 ms debounce.
        yield dict(op='run',moves=[[4,2,0],[10,0,0]])
        yield dict(op='nametables')
        yield dict(op='restore',slot=0)
        moves=[]
        for i in range(8):
            moves.extend([[4,1<<i,0],[10,0,0]])
        yield dict(op='run',moves=moves)
        yield dict(op='nametables')
    elif kind=='dma_sync_test':
        # The test leaves the backdrop black until Right is read on
        # either pad. Check both positive controls from the same state.
        yield dict(op='palette')
        for p1,p2 in ((128,0),(0,128)):
            yield dict(op='restore',slot=0)
            yield dict(op='run',moves=[[6,p1,p2]])
            yield dict(op='palette')
    else:
        raise ValueError('unknown controller probe')


def probe(rom,kind,frames):
    # Give interactive cartridges time to initialize before sending input.
    if frames<10 and kind in ('test_buttons','dma_sync_test'):
        return 'PENDING',kind
    requests=list(commands(kind,frames))
    response=subprocess.check_output(['bin/bloodnes','serve',rom],text=True,timeout=30,
        input=''.join(json.dumps(c)+'\n' for c in requests),env=dict(os.environ,BLOODNES_REGION='ntsc'))
    lines=response.splitlines()
    if len(lines)!=len(requests):
        raise ValueError('incomplete controller probe')
    screens=[]
    colors=[]
    for request,line in zip(requests,lines):
        data=json.loads(line)
        if isinstance(data,dict) and 'error' in data:
            raise ValueError(data['error'])
        if request['op']=='run' and data['jammed']:
            return 'HALT',data['pc']
        if request['op']=='nametables':
            screens.append(bytes(data[:960]))
        if request['op']=='palette':
            colors.append(data[0])
    if kind=='dma_sync_test':
        return ('PASS' if colors==[15,48,48] else 'FAIL'),colors
    final=screens[-1]
    if b'Failed' in final:
        return 'FAIL',kind
    if kind.encode() not in final or b'Passed' not in final:
        return 'PENDING',kind
    if kind=='test_buttons' and b'Failed' not in screens[0]:
        return 'FAIL','wrong button did not trigger failure'
    return 'PASS',kind
