import {Bloodnes} from './core.mjs';

const $ = id => document.getElementById(id);
const display = $('display').getContext('2d',{alpha:false});
const keymap = {KeyX:1,KeyZ:2,ShiftLeft:4,ShiftRight:4,Enter:8,
  ArrowUp:16,ArrowDown:32,ArrowLeft:64,ArrowRight:128};
const held = new Set();
let module, nes, cart, saveKey, image, audio, gain;
let paused=true, muted=false, pending=false;
let due=0, cursor=0, frames=0, measured=0, since=0;

function status(label) {
  $('status').textContent = label;
  $('status').dataset.mode = label;
}

function notice(text) { $('notice').textContent=text; }

function updateSound() {
  if (gain) gain.gain.value = muted || paused ? 0 : 1;
  $('sound').textContent=muted ? 'Unmute' : 'Mute';
}

function enableSound() {
  if (!window.AudioContext) return;
  try {
    if (!audio) {
      // Each frame is its own 48 kHz buffer. In a context at the device's rate, such
      // as 44.1 kHz, the browser resamples each one alone and the sound breaks at the joins.
      audio=new AudioContext({sampleRate:48000});
      gain=audio.createGain();
      gain.connect(audio.destination);
    }
    audio.resume().catch(()=>notice('Sound unavailable in this browser.'));
  } catch { notice('Sound unavailable in this browser.'); }
}

function queue(n) {
  if (!audio || muted || !n || audio.state!=='running') return;
  if (cursor>audio.currentTime+0.12) return;
  const buffer=audio.createBuffer(1,n,48000);
  const dst=buffer.getChannelData(0);
  for (let i=0;i<n;i++) dst[i]=nes.pcm[i]/32768;
  const source=audio.createBufferSource();
  source.buffer=buffer;
  source.connect(gain);
  if (cursor<audio.currentTime) cursor=audio.currentTime+0.04;
  source.start(cursor);
  cursor+=buffer.duration;
}

function pause(value) {
  if (!nes) return;
  paused=value;
  if (paused) held.clear();
  since=due=performance.now();
  measured=0;
  status(paused?'Paused':'Playing');
  $('pause').textContent=paused?'Resume':'Pause';
  $('step').disabled=!paused;
  $('fps').textContent='— FPS';
  $('frame').textContent='Frame '+frames;
  updateSound();
}

function draw() {
  if (image?.data.buffer!==nes.pixels.buffer) image=new ImageData(nes.pixels,256,240);
  display.putImageData(image,0,0);
}

function pad(device) {
  if (!device || device.mapping!=='standard') return 0;
  const b=device.buttons;
  let value=0;
  [0,2,8,9,12,13,14,15].forEach((i,j)=>{ if (b[i]?.pressed) value|=1<<j; });
  const [x,y]=device.axes;
  if(x<-.5) value|=64;
  if(x>.5) value|=128;
  if(y<-.5) value|=16;
  if(y>.5) value|=32;
  return value;
}

function clean(bits) {
  if ((bits&48)===48) bits&=~48;
  if ((bits&192)===192) bits&=~192;
  return bits;
}

function advance() {
  const pads=navigator.getGamepads?.() || [];
  let buttons=pad(pads[0]);
  for(const code of held) buttons|=keymap[code];
  const n=nes.frame(clean(buttons) | clean(pad(pads[1]))<<8);
  if (!paused) queue(n);
  frames++;
  measured++;
}

function tick(now) {
  requestAnimationFrame(tick);
  if (!nes || paused || now<due) return;
  try {
    const step=1000/(nes.pal?50.00698:60.09881);
    if (now-due>step*4) due=now;
    while (due<=now) { advance(); due+=step; }
    draw();
    if (now-since>=500) {
      $('fps').textContent=(1000*measured/(now-since)).toFixed(1)+' FPS';
      $('frame').textContent='Frame '+frames;
      measured=0;
      since=now;
      if (nes.status().halt) { pause(true); notice('CPU halted. Try restarting the game.'); }
    }
  } catch (error) { pause(true); notice(error.message); }
}

function start(bytes,title,key) {
  const next=new Bloodnes(module,bytes);
  nes?.close();
  nes=next;
  cart=bytes;
  saveKey=key;
  frames=0;
  held.clear();
  $('empty').hidden=true;
  $('change').textContent='Change game';
  $('title').textContent=title;
  $('region').textContent=nes.pal?'PAL':'NTSC';
  for (const id of ['pause','sound','restart','save','full']) $(id).disabled=false;
  try { $('restore').disabled=!localStorage.getItem(saveKey); }
  catch { $('save').disabled=$('restore').disabled=true; }
  notice('Save state keeps one checkpoint in this browser.');
  pause(false);
}

async function load(file) {
  if (!file || !module || pending) return;
  pending=true;
  pause(true);
  enableSound();
  try {
    if (file.size>8388608) throw Error('Choose a file up to 8 MiB.');
    const data=await file.arrayBuffer();
    const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
    const key='bloodnes:'+Array.from(hash,n=>n.toString(16).padStart(2,'0')).join('');
    start(new Uint8Array(data),file.name.replace(/\.(nes|zip)$/i,''),key);
  } catch (error) { notice(error.message); }
  finally { pending=false; }
}

function state(save) {
  if (!nes) return;
  try {
    if (save) {
      localStorage.setItem(saveKey,nes.request({op:'export'}));
      $('restore').disabled=false;
      notice('Saved frame '+frames+' in this browser.');
    } else {
      const result=nes.request({op:'import',state:localStorage.getItem(saveKey)});
      if (result.error) throw Error(result.error);
      frames=result.frame;
      pause(true);
      // Display the restored frame without advancing the console.
      const still=new Image();
      const active=nes, at=frames;
      still.onload=()=>{ if (nes===active && at===frames) display.drawImage(still,0,0); };
      still.src='data:image/png;base64,'+nes.request({op:'display'});
      notice('Restored frame '+frames+'. Press Space to resume.');
    }
  } catch(error) { notice('Checkpoint unavailable. '+error.message); }
}

$('open').onclick=$('change').onclick=()=>$('file').click();
$('file').onchange=()=>{ load($('file').files[0]); $('file').value=''; };
$('pause').onclick=()=>{ enableSound(); pause(!paused); };
$('step').onclick=()=>{ if(paused && nes){ advance(); draw(); $('frame').textContent='Frame '+frames; } };
$('sound').onclick=()=>{ muted=!muted; enableSound(); updateSound(); };
$('full').onclick=()=>$('screen').requestFullscreen().catch(()=>notice('Fullscreen unavailable.'));
$('restart').onclick=()=>start(cart,$('title').textContent,saveKey);
$('save').onclick=()=>state(true);
$('restore').onclick=()=>state(false);
window.addEventListener('dragover',e=>{e.preventDefault(); document.body.classList.add('drag');});
window.addEventListener('dragleave',()=>document.body.classList.remove('drag'));
window.addEventListener('drop',e=>{
  e.preventDefault(); document.body.classList.remove('drag'); load(e.dataTransfer.files[0]);
});
window.addEventListener('keydown',e=>{
  if (!nes || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code in keymap) held.add(e.code);
  else if (e.code==='Space') { if (!e.repeat) $('pause').click(); }
  else if (e.code==='Period') { if (!e.repeat) $('step').click(); }
  else return;
  e.preventDefault();
});
window.addEventListener('keyup',e=>held.delete(e.code));
window.addEventListener('blur',()=>held.clear());
document.addEventListener('visibilitychange',()=>{if (document.hidden) pause(true);});

try {
  const response=await fetch('bloodnes.wasm');
  if (!response.ok) throw Error('Missing Wasm module');
  module=await WebAssembly.compile(await response.arrayBuffer());
  status('Ready');
  $('open').disabled=$('change').disabled=false;
  requestAnimationFrame(tick);
} catch (e) { status('Unavailable'); notice(e.message); }
