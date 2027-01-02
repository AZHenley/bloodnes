"""Compare the pinned AccuracyCoin result slots on Bloodnes and native Libretro cores."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts, core_arguments, ROOT
from diagnostics import fetch, run

# The six holes in the pinned ROM's result block are not tests.
UNUSED={0x400,0x401,0x402,0x418,0x421,0x464}


def score(slots):
    if not slots:
        return 'UNAVAILABLE (core did not expose system RAM)'
    if len(slots)!=153:
        raise ValueError('wrong result block length')
    results={i:v & 3 for i,v in enumerate(slots,0x400) if i not in UNUSED}
    passed=sum(v==1 for v in results.values())
    failed=[f'${i:04X}' for i,v in results.items() if v==2]
    pending=len(results)-passed-len(failed)
    if pending:
        return f'INCOMPLETE ({passed} passed, {len(failed)} failed, {pending} unresolved)'
    return f'{passed}/147'+(' failed '+', '.join(failed) if failed else '')


def compare(args):
    entries=(ROOT/'tests/diagnostics.sha256').read_text().splitlines()
    entry,=(s for s in entries if s.endswith(' extra/AccuracyCoin.nes'))
    rom=fetch(entry)
    verdict,_,info=run(rom)
    print('Bloodnes',verdict,info,flush=True)
    with TemporaryDirectory() as td:
        folder=Path(td).resolve()
        # Avoid core sidecars next to the user's diagnostic.
        cart=folder/'coin.nes'
        cart.write_bytes(rom.read_bytes())
        movie=folder/'inputs.bin'
        for cmd,env in core_hosts(args,folder):
            for frames in (5400,16200):
                inputs=bytearray(2*frames)
                inputs[2*89]=8
                movie.write_bytes(inputs)
                proc=subprocess.run([*cmd,cart,movie,'--accuracycoin'],env=env,cwd=folder,
                                    capture_output=True,text=True,check=True,timeout=90)
                report=json.loads(proc.stdout.splitlines()[-1])
                if report['frames']!=frames:
                    raise ValueError(f'Expected {frames} frames, got {report["frames"]}')
                label=next(s for s in proc.stderr.splitlines() if s.startswith('core '))
                result=score(bytes.fromhex(report['results']))
                print(label,frames,result,flush=True)
                if not result.startswith('INCOMPLETE'):
                    break
    return verdict=='SCORE' and info=='147/147'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    core_arguments(parser)
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('--include required with --core')
    if not args.core and not args.lemurs:
        parser.error('provide --core or --lemurs')
    raise SystemExit(0 if compare(args) else 1)
