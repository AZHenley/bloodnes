"""Keep strict comparisons separate from timing offsets and blank frames."""
import unittest

from game_timing import agreement, boundaries, ram_matches


class Boundaries(unittest.TestCase):
    def test_same_frame_takes_precedence_across_cores(self):
        counts,misses=boundaries([10,20,30,40],[[20,10,50,60],[10,20,30,40]],2)
        self.assertEqual(counts,dict(same_frame=4))
        self.assertEqual(misses,[])

    def test_solid_nearby_and_missing(self):
        counts,misses=boundaries([0,7,8,9,10],[[0,9,10,7,8]],2)
        self.assertEqual(counts,dict(solid=1,nearby=4))
        self.assertEqual(misses,[])
        counts,misses=boundaries([1,2,3,4],[[4,2,0,1]],2)
        self.assertEqual(counts,dict(same_frame=1,unmatched=3))
        self.assertEqual(misses,[1,3,4])

    def test_ram_matches_use_every_byte_on_the_same_frame(self):
        a=bytes(2048)
        b=a[:-1]+bytes([1])
        self.assertEqual(ram_matches(a+b+b,a+a+b,3),{1,3})
        with self.assertRaises(ValueError):
            ram_matches(a,b[:-1],1)

    def test_reference_agreement_excludes_blanks_and_solo_runs(self):
        self.assertEqual(agreement([[5,6,0,7],[5,8,0,7]],[1,2,3]),[1])
        self.assertEqual(agreement([[5]],[1]),[])


if __name__=='__main__':
    unittest.main()
