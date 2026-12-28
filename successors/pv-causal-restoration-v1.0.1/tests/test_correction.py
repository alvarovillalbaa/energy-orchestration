from collections import namedtuple
import unittest

from run_corrected import ascending

Block=namedtuple("Block","total low high count")


class ReplayOrderTest(unittest.TestCase):
    def test_sorts_each_block_before_emitting_the_witness(self):
        blocks=[Block(5,1,3,3),Block(4,0,4,2)]
        groups={5:[(3,1),(1,2)],4:[(4,1),(0,1)]}
        self.assertEqual(list(ascending(blocks,lambda total,*_:groups[total])),[1,1,3,0,4])


if __name__=="__main__":
    unittest.main()
