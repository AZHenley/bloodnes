// Compare full browser output and intermediate states, including pixels
// outside the speed benchmark's sampling grid. Called by speed_verify.py.
import {readFileSync} from 'node:fs';
import {Bloodnes} from '../bin/web/core.mjs';

const [path, input, reference] = process.argv.slice(2);
const cart = readFileSync(path);
const pads = readFileSync(input);
const open = file => new Bloodnes(new WebAssembly.Module(readFileSync(file)), cart);
const a = open(reference);
const b = open(new URL('../bin/web/bloodnes.wasm', import.meta.url));
let frames = 0, samples = 0, states = 0;
try {
  for (let i = 0; i < pads.length; i += 2) {
    const buttons = pads.readUInt16LE(i);
    const n = a.frame(buttons);
    const m = b.frame(buttons);
    frames++;
    if (n !== m || !Buffer.from(a.pcm.buffer, a.pcm.byteOffset, n*2)
                          .equals(Buffer.from(b.pcm.buffer, b.pcm.byteOffset, m*2))) {
      throw Error('PCM mismatch on frame '+frames);
    }
    if (!Buffer.from(a.pixels.buffer, a.pixels.byteOffset, a.pixels.byteLength)
               .equals(Buffer.from(b.pixels.buffer, b.pixels.byteOffset, b.pixels.byteLength))) {
      throw Error('RGBA mismatch on frame '+frames);
    }
    samples += n;
    if (frames % 300 === 0) {
      if (a.request({op:'export'}) !== b.request({op:'export'})) {
        throw Error('State mismatch on frame '+frames);
      }
      states++;
    }
  }
  console.log(JSON.stringify({frames, samples, states}));
} finally {
  a.close();
  b.close();
}
