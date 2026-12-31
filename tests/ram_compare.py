"""Compare the same inputs at each emulator's frame boundary without time shifting."""
import base64
from collections import Counter
from itertools import groupby
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from endings import single_member
from explore import Bloodnes


def sample(nes, data, watch):
    total = bytearray()
    for start in range(0,len(data),512):
        block = data[start:start+512]
        pads = zip(block[::2],block[1::2])
        moves = [[len(list(g)),a,b] for (a,b),g in groupby(pads)]
        reply = nes.request('sample',moves=moves,watch=watch)
        values = base64.b64decode(reply['samples'],validate=True)
        if reply['end']['jammed'] or len(values)!=len(watch)*(len(block)//2):
            raise ValueError('incomplete frame trace')
        total.extend(values)
    return total


def trace(host, rom, path, count, folder):
    cmd, env = host
    with TemporaryDirectory(dir=folder) as work:
        result = subprocess.run([*cmd,'--native-video',rom,path],env=env,cwd=work,
                                check=True,capture_output=True,timeout=90)
        report = json.loads(result.stdout.splitlines()[-1])
        data = (Path(work)/'ram.bin').read_bytes()
        if report['frames']!=count or report['polls']<count or len(data)!=2048*count:
            raise ValueError('incomplete reference memory capture')
        return data


def compare(rom, name, moves, hosts, watch):
    data = b''.join(bytes((a,b))*n for n,a,b in moves)
    count = len(data)//2
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        cart = folder/'cart.nes'
        cart.write_bytes(single_member(rom,'.nes') if rom.suffix.lower()=='.zip' else rom.read_bytes())
        path = folder/'inputs.bin'
        path.write_bytes(data)
        refs = [trace(host,cart,path,count,folder) for host in hosts]
    totals = [Counter() for _ in hosts]
    locations = [Counter() for _ in hosts]
    first = [None]*len(hosts)
    with Bloodnes(rom) as nes:
        for index,(a,b) in enumerate(zip(data[::2],data[1::2])):
            frame = index+1
            status = nes.request('run',moves=[[1,a,b]])
            if status['jammed'] or status['frame']!=frame:
                raise ValueError(f'{name} stopped at frame {frame}')
            actual = nes.ram()
            if len(actual)!=2048:
                raise ValueError('incomplete local memory capture')
            for i,ref in enumerate(refs):
                expected = ref[2048*index:2048*frame]
                totals[i]['frames'] += 1
                if actual==expected:
                    totals[i]['identical'] += 1
                    continue
                for addr,(x,y) in enumerate(zip(actual,expected)):
                    if x==y:
                        continue
                    if first[i] is None:
                        first[i] = f'{name} frame {frame}, ${addr:04X} got {x}, reference {y}'
                    locations[i][addr] += 1
                    if addr in watch:
                        totals[i]['watched'] += 1
    return totals, locations, first


def compare_jobs(args, rom, jobs, watch):
    with TemporaryDirectory() as tmp:
        hosts = list(core_hosts(args,Path(tmp).resolve(),'ram_host.c'))
        def run(job):
            return compare(rom,*job,hosts,watch)
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(run,jobs))
    failed = False
    for i,core in enumerate(args.core):
        totals = sum((t[i] for t,_,_ in results),Counter())
        loc = sum((l[i] for _,l,_ in results),Counter())
        print(core.name, f"full CPU RAM identical on {totals['identical']}/{totals['frames']} frames,",
              f"{sum(loc.values())} byte differences, {totals['watched']} at watched addresses")
        if loc:
            print('First difference',next(f[i] for _,_,f in results if f[i]))
            print('Most frequent', ', '.join(f'${a:04X} × {n}' for a,n in loc.most_common(8)))
        failed |= bool(totals['watched'] or (args.strict_ram and loc))
    if failed:
        raise ValueError('frame-boundary memory comparison failed')
