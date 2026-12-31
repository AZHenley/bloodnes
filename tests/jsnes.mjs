// Standalone host for the unmodified npm package. Keep its code and the games local.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createInterface } from 'node:readline';

const [root, cart, movie] = process.argv.slice(2);
const meta = JSON.parse(readFileSync(join(root, 'package.json')));
if (meta.name !== 'jsnes') throw Error('Expected a JSNES package directory');
const {NES} = await import(pathToFileURL(join(root, meta.exports['.'].import)));
console.error('core JSNES', meta.version, 'Node', process.version);

function run(rom, pads, options = {}) {
  let frames = 0, samples = 0, video = 0;
  const nes = new NES({
    emulateSound: true, sampleRate: 48000,
    onFrame(pixels) {
      if (pixels.length !== 256*240) throw Error('Unexpected picture size');
      for (let y=0; y<240; y+=16) for (let x=0; x<256; x+=16)
        video = (video*33 + pixels[y*256+x]) >>> 0;
      frames++;
      if (options.capture?.includes(frames))
        writeFileSync(join(options.directory, frames+'.bin'), new Uint32Array(pixels));
    },
    onAudioSample() { samples++; }
  });
  nes.loadROM(rom);
  // Preserve the overscan area instead of blanking the outer eight pixels.
  nes.ppu.clipToTvSize = false;
  if (!pads.length || pads.length%2) throw Error('Expected two pad bytes per frame');
  for (let i=0; i<pads.length; i+=2) {
    for (let j=0; j<2; j++) {
      let next = pads[i+j], diff = next ^ (i ? pads[i+j-2] : 0);
      for (let b=0; diff; b++, diff>>=1) {
        if (diff&1) {
          if (next & (1<<b)) nes.buttonDown(j+1,b);
          else nes.buttonUp(j+1,b);
        }
      }
    }
    nes.frame();
  }
  if (frames !== pads.length/2 || samples < 400*frames) throw Error('Incomplete output');
  const report = {frames, samples, video, width:256, height:240};
  if (options.ram) report.ram = Buffer.from(nes.cpu.mem.subarray(0,2048)).toString('hex');
  if (options.tiles) report.tiles = Buffer.from(nes.ppu.vramMem.subarray(0x2000,0x2400)).toString('hex');
  return report;
}

if (cart) {
  console.log(JSON.stringify(run(readFileSync(cart), readFileSync(movie))));
} else {
  for await (const line of createInterface({input:process.stdin})) {
    const q = JSON.parse(line);
    const rom = readFileSync(q.cart), pads = readFileSync(q.movie);
    try {
      const start = performance.now();
      const report = run(rom, pads, q);
      report.ms = performance.now() - start;
      console.log(JSON.stringify(report));
    } catch (e) {
      console.log(JSON.stringify({error:String(e)}));
    }
  }
}
