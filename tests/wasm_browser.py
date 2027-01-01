# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright", "numpy", "pillow"]
# ///
"""Verify the browser UI and replay both reviewed Super Mario Bros. routes inside Chrome."""
import argparse
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

from endings import ROOT, cartridges, inputs
from record_smb1 import DIGEST, WATCH


# Stand in for a 44.1 kHz audio device. A rate that the page asks for still wins.
DEVICE = """const Context=AudioContext;
window.AudioContext=class extends Context {
  constructor(options) { super({sampleRate:44100,...options}); window.sound=this; }
};"""


def controls(page,cart):
    page.wait_for_function("document.querySelector('#status').textContent==='Ready'")
    page.screenshot(path=ROOT/'.cache/web/ready.png')
    page.locator('#file').set_input_files(cart)
    page.wait_for_function("document.querySelector('#status').textContent==='Playing'")
    page.wait_for_function("document.querySelector('#fps').textContent.includes('.')")
    # At any other rate each frame is resampled alone and the sound breaks at the joins.
    assert page.evaluate('sound.sampleRate')==48000
    page.keyboard.press('Space')
    def frame():
        return int(page.locator('#frame').inner_text().split()[1])
    before=frame()
    assert before>0 and page.locator('#status').inner_text()=='Paused'
    page.locator('#save').click()
    assert 'Saved frame' in page.locator('#notice').inner_text()
    page.keyboard.press('Period')
    assert frame()==before+1
    page.locator('#restore').click()
    assert frame()==before and 'Restored frame' in page.locator('#notice').inner_text()
    page.locator('#restart').click()
    page.wait_for_function("document.querySelector('#status').textContent==='Playing'")
    page.keyboard.press('Space')
    page.locator('#sound').click()
    assert page.locator('#sound').inner_text()=='Unmute'
    page.set_viewport_size(dict(width=375,height=812))
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.set_viewport_size(dict(width=1152,height=830))
    print('PASS Chrome load, play, pause, step, save, restore, mute and narrow layout',flush=True)


RUN = """async ({rom,watch,pads}) => {
  const {Bloodnes}=await import('./core.mjs');
  const module=await WebAssembly.compileStreaming(fetch('./bloodnes.wasm'));
  const decode=s=>Uint8Array.from(atob(s), c=>c.charCodeAt(0));
  const nes=new Bloodnes(module,decode(rom),{region:'ntsc'});
  const moves=decode(pads), trace=new Uint8Array(moves.length/2*watch.length);
  const stages=new Set();
  const display=document.querySelector('canvas').getContext('2d');
  let samples=0;
  for (let i=0;i<moves.length;i+=2) {
    samples+=nes.frame(moves[i]|moves[i+1]<<8);
    const ram=nes.ram();
    for (let k=0;k<watch.length;k++) trace[i/2*watch.length+k]=ram[watch[k]];
    if (i/2>=194 && ram[watch[7]]===1 && ram[watch[5]]===8)
      stages.add((ram[watch[0]]+1)+'-'+(ram[watch[1]]+1));
    if (i%240===0 || i===moves.length-2)
      display.putImageData(new ImageData(nes.pixels,256,240),0,0);
    if (i%4096===0) await new Promise(resolve=>setTimeout(resolve,0));
  }
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',trace)),
                          x=>x.toString(16).padStart(2,'0')).join('');
  const result={digest,stages:[...stages],samples,...nes.status()};
  nes.close();
  return result;
}"""


def run(args):
    folder=ROOT/'.cache/web'
    folder.mkdir(exist_ok=True,parents=True)
    cases={c['movie']:c for c in json.loads((ROOT/'tests/endings.json').read_text())}
    cart=cartridges(args.games)[cases['3728.zip']['cart_sha256']]
    handler=partial(SimpleHTTPRequestHandler,directory=str(ROOT/'bin/web'))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(channel='chrome')
        print(browser.version,flush=True)
        page=browser.new_page(viewport=dict(width=1152,height=830))
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.add_init_script(DEVICE)
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        controls(page,cart)
        for name,digest in DIGEST.items():
            case=cases[name]
            pads=inputs(case,ROOT/'.cache/endings/inputs',False)+bytes(2*case['tail'])
            report=page.evaluate(RUN,dict(rom=b64encode(cart.read_bytes()).decode(),
                                          pads=b64encode(pads).decode(),watch=WATCH))
            assert report['digest']==digest and not report['halt'],report
            assert all(report[k]==v for k,v in case['expected'].items()), report
            expected=([f'{w}-{l}' for w in range(1,9) for l in range(1,5)] if name=='3728.zip'
                      else '1-1 1-2 4-1 4-2 8-1 8-2 8-3 8-4'.split())
            assert report['stages']==expected and report['samples']>700*report['frames']
            page.locator('canvas').screenshot(path=folder/(name+'.chrome.png'))
            print('PASS',name,report,flush=True)
        assert not errors,errors
        browser.close()
        server.shutdown()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('games',type=Path)
    run(p.parse_args())
