"""Regenerate the main CPU loop's direct cases from the scalar addressing modes."""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]/'src'
BEGIN = '            // Begin generated cases (tools/dispatch.py)'
END = '            // End generated cases'


def generate(cpu):
    modes = dict(re.findall(r'const (\w+_MODES):str="([^"]+)"', cpu))
    table = ''.join(modes[key] for key in re.findall(r'\$\{(\w+_MODES)\}',cpu))
    assert len(table)==256
    # Specialize the existing scalar helpers with a constant opcode. An
    # indexed RAM or PRG case must also cover the dummy read's original
    # page. All other addresses fall through to the mapper and I/O path.
    yield BEGIN
    for op,mode in enumerate(table):
        key = f'0x{op:02x}'
        kind = op >> 5
        store = ['r.y','r.a','r.x','r.a & r.x'][op&3]
        if op in (0xe8,0xc8,0xca,0x88,0x18,0x38,0x8a,0x98,0xaa,0xa8,
                  0x0a,0x2a,0x4a,0x6a,0xea,0xba,0x9a,0xd8,0xf8,0xb8):
            body = f'register_op(mut r,{key}); latch=arg; pc+=1; left-=2'
        elif mode=='#':
            body = f'latch=arg; read_op(mut r,{key},arg); pc+=2; left-=2'
        elif mode in 'zxy':
            pos = {'z':'arg','x':'(arg+r.x)','y':'(arg+r.y)'}[mode]
            loc = f'ram[{pos}.to_u64()]'
            cost = 3 + (mode!='z')
            # A polling loop can repeatedly store the same value. Preserve
            # the saved registers only when the zero-page byte is unchanged.
            write = f'{loc}=latch; previous=0'
            if mode=='z' and (op in (0x84,0x85,0x86) or op & 3 == 2):
                write = f'if {loc}!=latch {{ {write} }}'
            if kind==4:
                body = f'latch={store}; {write}'
            elif op&2 and kind!=5:
                cost += 2
                body = 'if left<6 { break }; ' if cost==6 else ''
                body += f'latch=shift_value(mut r,{kind},{loc}); {write}'
                if op&1:
                    body += f'; read_op(mut r,{key},latch)'
            else:
                body = f'latch={loc}; read_op(mut r,{key},latch)'
            body += f'; pc+=2; left-={cost}'
        elif (mode in 'abcij' and op%4==1 or
              mode in 'abc' and op in (0x8c,0x8e,0xac,0xbc,0xae,0xbe,0x2c,0xcc,0xec)):
            indirect = mode in 'ij'
            size = 2 if indirect else 3
            # ($nn,X) always takes six clocks. ($nn),Y takes five for
            # a read on the original page, six on a crossing or store.
            cost = 4 if not indirect else 6 if mode=='i' else 5
            index = {'b':'+r.x.to_u16()','c':'+r.y.to_u16()','j':'+r.y.to_u16()'}.get(mode,'')
            yield f'            {key} => {{'
            if indirect:
                yield '                if left<6 { break }'
                z = 'arg' if mode=='j' else 'arg+r.x'
                yield f'                let z={z}; let base=word(ram[z.to_u64()],ram[(z+1).to_u64()])'
                yield f'                let addr=base{index}'
            else:
                yield f'                let base=word(arg,code[i+2]); let addr=base{index}'
            if kind==4:
                yield '                if base<8192 && addr<8192 {'
                yield f'                    latch={store}; ram[(addr & 2047).to_u64()]=latch; previous=0'
                yield f'                    left-={cost+bool(index)}; pc+={size}; continue'
                yield '                }'
            else:
                yield '                if base<8192 && addr<8192 || base>=32768 && addr>=32768 && !ex {'
                yield '                    latch=if addr<8192 { ram[(addr & 2047).to_u64()] } else { mapped_program(c.bus.board,addr) }'
                if index:
                    yield '                    if (base^addr) & 0xff00 != 0 { left-=1 }'
                yield f'                    read_op(mut r,{key},latch); left-={cost}; pc+={size}; continue'
                yield '                }'
            yield '            }'
            continue
        else:
            continue
        # Try the multi-instruction forms only at their first opcode.
        # The same scalar case handles short budgets and page boundaries.
        if op in (0x18,0x29,0x36,0x66,0x76):
            block = {0x18:'carry_from_zero',0x29:'masked_xor',0x66:'rotate_word'}.get(op,'rotate_indexed')
            args = 'mut r,code,i,mut pc,mut left,mut latch'
            if op!=0x18:
                args += ',mut ram,mut previous'
            yield f'            {key} => {{'
            yield f'                if !ex && {block}({args}) {{ continue }}'
            yield f'                {body}; continue'
            yield '            }'
            continue
        yield f'            {key} => {{ {body}; continue }}'
    yield END


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    path=ROOT/'span.blood'
    text=path.read_text()
    start=text.index(BEGIN)
    stop=text.index(END,start)+len(END)
    new=text[:start]+'\n'.join(generate((ROOT/'cpu.blood').read_text()))+text[stop:]
    if parser.parse_args().check:
        if new!=text:
            raise SystemExit('Run python3 tools/dispatch.py to regenerate span.blood')
    else:
        path.write_text(new)
