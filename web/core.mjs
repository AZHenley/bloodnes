// One Wasm instance per game. Refresh typed views whenever linear memory grows.
export class Bloodnes {
  constructor(module, cart, {region='auto', ram='zero', ppu='ready', ee=false, lxa=ee?'EE':'auto'}={}) {
    const e = this.e = new WebAssembly.Instance(module, {}).exports;
    e.__wasm_call_ctors?.();
    const timing = ['auto','ntsc','pal'].indexOf(region);
    const pattern = ['zero','striped','ones'].indexOf(ram);
    const model = ['auto','EE','FF'].indexOf(lxa);
    if (timing<0 || pattern<0 || model<0 || !['ready','reset'].includes(ppu)) throw Error('Invalid power-on settings');
    if (!cart.length || cart.length>8388608) throw Error('Choose a cartridge up to 8 MiB');
    const open = ppu==='reset' ? e.bn_open_reset_ppu : e.bn_open;
    this.handle = this.input(cart, (p,n)=>open(p,n,timing,pattern,model));
    if (!this.handle) throw Error('Unsupported or invalid cartridge');
    this.buffer = this.allocate(61440*4 + 2048);
    this.out = this.allocate(1048576);
    this.refresh();
    this.pal = this.status().pal;
  }

  allocate(n) {
    const ptr = this.e.blood_alloc(n,16) >>> 0;
    if (!ptr) throw Error('Out of WebAssembly memory');
    return ptr;
  }

  input(bytes, call) {
    const p = this.allocate(bytes.length);
    try {
      new Uint8Array(this.e.memory.buffer,p,bytes.length).set(bytes);
      return call(p,bytes.length);
    } finally {
      this.e.blood_free(p,bytes.length);
    }
  }

  refresh() {
    const memory = this.e.memory.buffer;
    if (memory!==this.memory) {
      this.memory = memory;
      this.pixels = new Uint8ClampedArray(memory,this.buffer,61440*4);
      this.pcm = new Int16Array(memory,this.buffer+61440*4,1024);
    }
  }

  // Pixels are RGBA bytes, sound is signed 16-bit mono at 48 kHz.
  frame(pads=0, output=true) {
    const n = this.e.bn_frame(this.handle,pads & 65535,this.buffer,output?61440:0,
                              this.buffer+61440*4,output?1024:0);
    if (n<0) throw Error('Audio overflow');
    this.refresh();
    return n;
  }

  request(query) {
    const send = (p,n)=>this.e.bn_request(this.handle,p,n,this.out,1048576);
    const n = query ? this.input(new TextEncoder().encode(JSON.stringify(query)),send) : send(0,0);
    if (!n) throw Error('Agent response too large');
    this.refresh();
    return JSON.parse(new TextDecoder().decode(new Uint8Array(this.memory,this.out,n)));
  }

  // RAM is a snapshot in the shared reply buffer. Consume before another request.
  ram() {
    this.e.bn_ram(this.handle,this.out,2048);
    this.refresh();
    return new Uint8Array(this.memory,this.out,2048);
  }

  status() { return this.request(null); }

  movie(bytes) {
    if (!this.input(bytes,(p,n)=>this.e.bn_movie(this.handle,p,n))) throw Error('Invalid controller movie');
  }

  close() {
    if (!this.handle) return;
    this.e.bn_close(this.handle);
    this.e.blood_free(this.buffer,61440*4+2048);
    this.e.blood_free(this.out,1048576);
    this.handle = 0n;
  }
}
