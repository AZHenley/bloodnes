"""Behavior checks for the four pinned dmc_tests ROMs, which have no verdict.

The fixtures play alternating bits at NTSC rate 0 (428 clocks per bit).
They mark CPU observations with DAC writes. Check the resulting transitions
against https://www.nesdev.org/wiki/DMC independently of the end PC or audio
hash. These checks do not cover the mixer, speaker output or sub-instruction
timing of the DMA itself.
"""
import json
import subprocess

PERIOD=428
NAMES={'buffer_retained','latency','status','status_irq'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def edge(event):
    # Recover the last timer edge from a post-instruction sample.
    return event['cycles']+event['countdown']-PERIOD


def verify(kind, events):
    require(all(e['rate'] & 15==0 for e in events),'unexpected sample rate')
    pairs=list(zip(events,events[1:]))
    starts=[b for a,b in pairs if not a['left'] and b['left']]
    playing=[b for a,b in pairs if a['quiet'] and not b['quiet']]
    ends=[b for a,b in pairs if not a['quiet'] and b['quiet']]
    count=4 if kind=='latency' else 1
    require(len(starts)==len(playing)==len(ends)==count,'incomplete playback or unexpected restart')
    for start,on,off in zip(starts,playing,ends):
        require(start['left']==17 and start['quiet'],'unexpected sample start')
        expected=start['cycles']+start['countdown']+(start['bits']-1)*PERIOD
        require(on['bits']==8 and edge(on)==expected,'playback did not wait for the byte boundary')
        require(edge(off)>edge(on) and (edge(off)-edge(on))%(8*PERIOD)==0,'partial output byte')
    changes=[b for a,b in pairs if a['dac']!=b['dac']]
    if kind=='latency':
        require(len({e['bits'] for e in starts})==4,'missing timer phases')
        for on in playing:
            first=next((e for e in changes if e['cycles']>on['cycles']),None)
            require(first and first['dac']==38 and edge(first)==edge(on)+PERIOD,'wrong first output bit')
        return 'four start phases and first output edges'
    if kind=='buffer_retained':
        require(any(e['quiet'] and e['buffered'] and not e['left'] for e in events),
                'no buffered byte after disable')
        require(edge(ends[0])-edge(playing[0])==8*PERIOD,'expected exactly one retained byte')
        require([e['dac'] for e in changes]==[32]+[34,32]*4,'retained byte output mismatch')
        return 'one complete byte after disable'
    # Both status probes write zero when the final fetch is observed.
    # The current shift register and the newly buffered byte still play.
    require(kind in {'status','status_irq'},'unknown probe')
    fetches=[b for a,b in pairs if a['left']>b['left']]
    require([e['left'] for e in fetches]==list(range(16,-1,-1)),'missing sample fetch')
    last=fetches[-1]
    require(last['buffered'] and not last['quiet'],'missing last buffered byte')
    require([e for e in events if e['irq']]==([last] if kind=='status_irq' else []),
            'IRQ must indicate the final fetch only when enabled')
    marker=next((e for e in changes if e['dac']==0),None)
    require(marker and last['cycles']<marker['cycles']<edge(last)+PERIOD and not marker['irq'],
            'CPU did not acknowledge completion before the next bit')
    tail=[e for e in changes if marker['cycles']<e['cycles']<=ends[0]['cycles']]
    require([e['dac'] for e in tail]==[2,0]*8 and edge(ends[0])==edge(last)+16*PERIOD,
            'expected two output bytes after final fetch')
    return 'final fetch, CPU response and 16 trailing bits'


def capture(rom):
    query=json.dumps(dict(op='dmc_trace',steps=100000,limit=512))+'\n'
    return json.loads(subprocess.check_output(['bin/bloodnes','serve',rom],text=True,input=query,timeout=10))


def probe(rom):
    trace=capture(rom)
    if trace['jammed']: return 'HALT','during DMC trace'
    if trace['truncated']: return 'ERROR','truncated DMC trace'
    try:
        return 'PROBE',verify(rom.stem,trace['events'])
    except ValueError as exc:
        return 'FAIL',str(exc)
