# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Time both cores in Chrome without display pacing. No game files on the web server."""
import argparse
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from statistics import geometric_mean, median
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright

from compatibility import read_cart
from gameplay import SCRIPTS, controls
from compare import ROOT
import speed_suite

BENCH = """async ({game,pads})=>{
  const {Bloodnes}=await import('./core.mjs');
  const {NES}=await import('./jsnes/index.js');
  const module=await WebAssembly.compileStreaming(fetch('./bloodnes.wasm'));
  const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
  const rom=decode(game), keys=decode(pads);
  function trial(wasm){
    let frames=0, samples=0, crc=0;
    function picture(pixels){
      for(let y=0;y<240;y+=16) for(let x=0;x<256;x+=16)
        crc=(crc*33+pixels[y*256+x])>>>0;
      frames++;
    }
    const start=performance.now();
    if(wasm){
      const nes=new Bloodnes(module,rom);
      let pixels;
      for(let i=0;i<keys.length;i+=2){
        samples+=nes.frame(keys[i]|keys[i+1]<<8);
        if(pixels?.buffer!==nes.memory)
          pixels=new Uint32Array(nes.memory,nes.pixels.byteOffset,61440);
        picture(pixels);
      }
      nes.close();
    } else {
      const nes=new NES({sampleRate:48000,emulateSound:true,onFrame:picture,onAudioSample(){samples++}});
      nes.loadROM(rom);
      nes.ppu.clipToTvSize=false;
      for(let i=0;i<keys.length;i+=2){
        for(let p=0;p<2;p++){
          const buttons=keys[i+p];
          let change=buttons^(i ? keys[i+p-2] : 0);
          for(let b=0;change;b++,change>>=1) if(change&1){
            if (buttons&(1<<b)) nes.buttonDown(p+1,b); else nes.buttonUp(p+1,b);
          }
        }
        nes.frame();
      }
    }
    const elapsed=performance.now()-start;
    if (frames!==keys.length/2 || samples<400*frames) throw Error('Incomplete run');
    return {fps:1000*frames/elapsed,samples,crc};
  }
  const results=[[],[]];
  for(let n=0;n<6;n++)for(const i of [n%2,1-n%2]) results[i].push(trial(i===0));
  // Outside the timing window, verify each core reacted to its pad inputs.
  keys.fill(0);
  for(const i of [0,1]) {
    if(trial(i===0).crc===results[i][0].crc) throw Error('No observable input effect');
  }
  return results;
}"""


def benchmark(args):
    paths = speed_suite.resolve(args.suite) if args.suite else args.games
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        root=Path(tmp)
        for f in ('bloodnes.wasm','core.mjs'):
            shutil.copyfile(ROOT/'bin/web'/f,root/f)
        (root/'index.html').write_text('<!doctype html><title>Bench</title>')
        shutil.copytree(args.jsnes/'src',root/'jsnes')
        handler=partial(SimpleHTTPRequestHandler,directory=tmp)
        with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            browser=pw.chromium.launch(channel='chrome')
            result=dict(chrome=browser.version,jsnes=json.loads((args.jsnes/'package.json').read_text())['version'],
                        bloodnes=[],javascript=[])
            if args.suite:
                result['games']=[r['game'] for r in speed_suite.games()]
            for i,path in enumerate(paths):
                page=browser.new_page()
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                rows=page.evaluate(BENCH,dict(game=b64encode(read_cart(path)).decode(),
                                           pads=b64encode(controls(SCRIPTS[i%2],1500)).decode()))
                page.close()
                for name,trials in zip(('bloodnes','javascript'),rows):
                    if len({(t['samples'],t['crc']) for t in trials})!=1:
                        raise ValueError('Inconsistent results')
                    rates=[t['fps'] for t in trials[2:]]
                    result[name].append(dict(fps=median(rates),trials=rates,crc=trials[0]['crc'],samples=trials[0]['samples']))
                    print(i,name,median(rates),flush=True)
            browser.close()
            server.shutdown()
    for name in ('bloodnes','javascript'):
        print(name,geometric_mean(r['fps'] for r in result[name]))
    args.output.write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('jsnes',type=Path)
    p.add_argument('games',nargs='*',type=Path)
    p.add_argument('--suite',type=Path,help='resolve the 50 pinned games in this folder')
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    if (args.suite and args.games) or (not args.suite and len(args.games)!=4):
        p.error('provide four games or --suite FOLDER')
    benchmark(args)
