"""Synthetic tests of the seeded gameplay fuzzer and its command reducer."""
import random
from pathlib import Path
import tempfile
import unittest

from play_fuzz import Bloodnes, exercise, minimize, physical_pad, reduce_halt, segment
from protocol import probe


class GameplayTests(unittest.TestCase):
    def test_control_masks(self):
        for v in range(256):
            p=physical_pad(v)
            self.assertEqual(p&15,v&15)
            self.assertEqual(p&48,0 if v&48==48 else v&48)
            self.assertEqual(p&192,0 if v&192==192 else v&192)
        a=random.Random(101)
        b=random.Random(101)
        for _ in range(2048):
            raw=segment(a)
            safe=segment(b,True)
            raw[1]=physical_pad(raw[1])
            if len(raw) in (3,5) and raw[2]!='paddle':
                raw[2:]=map(physical_pad,raw[2:])
            self.assertEqual(raw,safe)

    def test_reduction(self):
        self.assertEqual(minimize(list(range(64)),lambda s:13 in s and 27 in s),[13,27])

    def test_seed_and_halt_reproducer(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'probe.nes'
            path.write_bytes(probe())
            with Bloodnes(path) as nes:
                r={}
                exercise(nes,4931,5,r)
                self.assertEqual(r['status'],'pass')
            # Latch the first controller. Execute JAM when A is down.
            data=bytearray(probe())
            code=bytes.fromhex('a901 8d1640 a900 8d1640 ad1640 2901 f0ef 02')
            data[16:16+len(code)]=code
            path.write_bytes(data)
            with Bloodnes(path) as nes:
                before=nes.export_state()
                stream=[dict(op='cpu',steps=20),dict(op='run',moves=[[3,0,0],[2,129,0],[3,0,0]])]
                reduced=reduce_halt(nes,stream,before)
                self.assertEqual(reduced,[dict(op='run',moves=[[2,1,0]])])
                nes.import_state(before)
                self.assertTrue(nes.request(**reduced[0])['jammed'])


if __name__=='__main__':
    unittest.main()
