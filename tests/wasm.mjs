#!/usr/bin/env node
// Exercise the browser build through the existing native test runners.
import {readFileSync, writeFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {Bloodnes} from '../bin/web/core.mjs';

const [command, path, a, b, c, d] = process.argv.slice(2);
const module = await WebAssembly.compile(readFileSync(new URL('../bin/web/bloodnes.wasm',import.meta.url)));
const env = process.env;
let nes;
try {
  nes = new Bloodnes(module,readFileSync(path),{
    region:env.BLOODNES_REGION, ram:env.BLOODNES_POWER_RAM,
    ppu:env.BLOODNES_POWER_PPU, lxa:env.BLOODNES_LXA
  });
} catch (error) {
  if (error.message!=='Unsupported or invalid cartridge') throw error;
  console.error('invalid header, unsupported mapper or truncated data');
  process.exit(1);
}
const print = o=>console.log(JSON.stringify(o));
function screen(dest) {
  if (dest) writeFileSync(dest, Buffer.from(nes.request({op:'image'}),'base64'));
}

if (command==='info') {
  const {pal,mapper,mirror,battery,prg,chr}=nes.status();
  print({region:pal?'pal':'ntsc',mapper,mirror,battery,prg,chr});
} else if (command==='serve') {
  for await (const line of createInterface({input:process.stdin})) {
    try { print(nes.request(JSON.parse(line))); }
    catch (e) { print({error:String(e)}); }
  }
} else if (command==='trace') {
  const size=Number(b)*10;
  const buf=nes.allocate(size*4);
  nes.e.bn_trace(nes.handle,Number(a),buf,size);
  const values=new Uint32Array(nes.e.memory.buffer,buf,size);
  for (let i=0;i<size;i+=10) console.log(values.subarray(i,i+10).join(' '));
  nes.e.blood_free(buf,size*4);
} else if (command==='test') {
  nes.e.bn_test(nes.handle,Number(a));
  print(nes.status());
} else if (command==='run' || command==='replay') {
  const replay=command==='replay';
  const pads=replay ? readFileSync(a) : c ? readFileSync(c) : [];
  if (replay) nes.movie(pads);
  const count=replay ? Number(b)+Number(c) : Number(a);
  let last=0, finished=0;
  for(let i=0;i<count;i++) {
    nes.frame(pads[i*2] | (pads[i*2+1]<<8));
    if (replay && !finished) {
      last=nes.e.bn_ram(nes.handle,0,0);
      if (last*2===pads.length) finished=i+1;
    }
  }
  screen(replay ? d : b);
  const status=nes.status();
  if (replay) {
    status.input_frame=finished;
    status.complete=finished>0 && finished<=Number(b);
  }
  print(status);
} else if (command==='bench') {
  const pads=readFileSync(a);
  let samples=0, video=0, pcm=2166136261;
  const check=env.BLOODNES_BENCH_PCM==='1';
  for(let i=0;i<pads.length;i+=2) {
    const n=nes.frame(pads[i] | (pads[i+1]<<8));
    samples+=n;
    const bytes=nes.pixels;
    for(let y=0;y<240;y+=16) for(let x=0;x<256;x+=16) {
      const j=(y*256+x)*4;
      const rgb=(bytes[j]<<16)|(bytes[j+1]<<8)|bytes[j+2];
      video=(video*33+rgb)>>>0;
    }
    if (check) for(let j=0;j<n;j++) pcm=Math.imul(pcm^(nes.pcm[j]&65535),16777619)>>>0;
  }
  const result=nes.status();
  if (result.halt) throw Error('CPU halted during benchmark');
  print({frames:result.frames,samples,width:256,height:240,video,pcm_hash:check?pcm:undefined});
} else throw Error('Unsupported command '+command);
nes.close();
