"""Check diagnostic scoring with malformed output and one fault per audio probe."""
from pathlib import Path

from coin_compare import score
from diagnostics import READ_CRCS, fetch, read_crc
from dmc_probes import NAMES, capture, verify


def corrupt(kind, events):
    if kind=='latency':
        # Delay one activation by one CPU clock.
        next(e for e in events if not e['quiet'])['cycles']+=1
    elif kind=='buffer_retained':
        next(e for e in events if e['buffered'])['buffered']=False
    elif kind=='status_irq':
        next(e for e in events if e['irq'])['irq']=False
    else:
        # The CPU observes the end of the sample too early.
        next(e for e in events if e['left']==1)['dac']=0


def checks():
    slots=bytearray([0x11]*153)
    for i in [0,1,2,24,33,100]:
        slots[i]=0
    assert score(slots)=='147/147'
    slots[-1]=0x12
    assert score(slots)=='146/147 failed $0498'
    slots[4]=0
    assert score(slots)=='INCOMPLETE (145 passed, 1 failed, 1 unresolved)'
    assert score(b'').startswith('UNAVAILABLE')
    for expected in READ_CRCS.values():
        for crc in expected:
            row=crc.center(32)
            assert read_crc(row,expected)[0]=='PASS'
            for malformed in (row+row,row[1:9],b' ' * 32,b'x'+row):
                assert read_crc(malformed,expected)[0]=='ERROR'
        assert read_crc(b'D84F6815'.center(32),expected)[0]=='FAIL'
    entries=Path('tests/diagnostics.sha256').read_text().splitlines()
    for kind in sorted(NAMES):
        entry,=(e for e in entries if e.endswith(f' extra/dmc_tests/{kind}.nes'))
        events=capture(fetch(entry))['events']
        verify(kind,events)
        corrupt(kind,events)
        try:
            verify(kind,events)
        except ValueError:
            continue
        raise AssertionError(f'{kind} missed the injected fault')


if __name__=='__main__':
    checks()
    print('PASS checksum scoring and injected DMC faults')
