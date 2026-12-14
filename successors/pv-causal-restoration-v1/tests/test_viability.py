from functools import cache
from types import SimpleNamespace
import unittest

from viability import Block, certificate, critical_states, remaining, replay, suffixes

GRID=SimpleNamespace(efficiency_num=1,efficiency_den=2,energy_units_per_Wh=1)


def finite_game(blocks,opening,capacity,cap):
    @cache
    def allowed(i,n,remaining_power,stock):
        if i==len(blocks):
            return stock==opening
        block=blocks[i]
        if not n:
            return allowed(i+1,blocks[i+1].count,blocks[i+1].total,stock) if i+1<len(blocks) else stock==opening
        for power in range(block.low,block.high+1):
            surplus=remaining_power-power
            if not (n-1)*block.low<=surplus<=(n-1)*block.high:
                continue
            difference=power-block.target
            if difference < -cap:
                return False
            low=stock+2*min(0,difference)
            high=min(capacity,low+min(cap,max(0,difference)))
            if not any(allowed(i,n-1,surplus,t) for t in range(max(0,low),high+1)):
                return False
        return True
    return allowed(0,blocks[0].count,blocks[0].total,opening)


class ViabilityTests(unittest.TestCase):
    def test_offline_stock_can_exist_where_online_restoration_conflicts(self):
        blocks=[Block(2,4,2,2,1),Block(2,2,0,2,1)]
        _,_,flags,weakest,_=certificate(blocks,3,6,(0,4),GRID)
        self.assertEqual(flags,["conflicting_continuations"])
        self.assertEqual(weakest[0],-1)
        self.assertFalse(any(finite_game(blocks,s,6,3) for s in range(5)))

    def test_feasible_block_uncertainty_replays_both_orders(self):
        blocks=[Block(2,5,2,3,0),Block(2,1,0,1,1)]
        cap,capacity=3,6
        tail,band,flags,_,_=certificate(blocks,cap,capacity,(0,4),GRID)
        self.assertEqual(flags,[])
        for opening in range(band[0],band[1]+1):
            self.assertTrue(finite_game(blocks,opening,capacity,cap))
            for values in ([2,3,0,1],[3,2,1,0]):
                r=replay(blocks,values,tail,opening,capacity,cap,GRID)
                self.assertEqual(r["opening_Wh"],r["closing_Wh"])

    def test_clamp_covers_every_integer_remaining_sum(self):
        blocks=[Block(3,6,0,4,2),Block(3,9,1,5,3)]
        tails=suffixes(blocks,3,GRID)
        for (index,n,s,a,b),result in critical_states(blocks,tails,3,GRID):
            direct=[remaining(blocks[index],n,x,tails[index+1],3,GRID) for x in range(a,b+1)]
            self.assertTrue(a<=s<=b)
            self.assertEqual(result.total+result.depletion,min(r.total+r.depletion for r in direct))
            self.assertEqual(result.prefix-result.depletion,max(r.prefix-r.depletion for r in direct))


if __name__=="__main__":
    unittest.main()
