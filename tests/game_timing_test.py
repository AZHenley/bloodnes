"""Keep strict comparisons separate from timing offsets and blank frames."""
import unittest

from game_timing import boundaries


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


if __name__=='__main__':
    unittest.main()
