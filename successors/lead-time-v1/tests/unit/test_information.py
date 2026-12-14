from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import record
common=record.common
import planner
import verification

def card(function, finite=None):
    return [tuple(function)]+[()]*6, [tuple([None]*9 if finite is None else finite)]+[(None,)*9]*6

def piece(lo,hi,m,b): return tuple(map(Q,(lo,hi,m,b)))

class MeanTests(unittest.TestCase):
    def mean(self,a,b):
        claimed = planner.mean_card(a,b); verification.verify_mean(claimed,a,b); return claimed

    def test_affine_average(self):
        a=card([piece(0,2,2,1)]); b=card([piece(0,2,-1,4)])
        self.assertEqual(self.mean(a,b)[0][0],(piece(0,2,Q(1,2),Q(5,2)),))

    def test_touching_domains_leave_one_atom(self):
        a=card([piece(0,1,2,1)]); b=card([piece(1,2,-1,4)])
        f=self.mean(a,b)[0][0]
        self.assertEqual(planner.value.at(f,Q(1)),Q(3)); self.assertIsNone(planner.value.at(f,Q(0)))
        self.assertTrue(all(p[0]==p[1]==1 for p in f))

    def test_isolated_atom_retained(self):
        a=card([piece(0,0,0,2),piece(1,2,0,4)]); b=card([piece(0,2,0,6)])
        f=self.mean(a,b)[0][0]
        self.assertEqual(planner.value.at(f,Q(0)),4); self.assertIsNone(planner.value.at(f,Q(1,2)))

    def test_gap_is_not_bridged(self):
        a=card([piece(0,Q(1,2),0,1),piece(Q(3,2),2,0,1)]); b=card([piece(0,2,0,3)])
        f=self.mean(a,b)[0][0]; self.assertIsNone(planner.value.at(f,Q(1)))

    def test_empty_branch_forbids_everything(self):
        self.assertEqual(self.mean(card([]),card([piece(0,2,0,1)]))[0][0],())

    def test_overlapping_lower_envelopes(self):
        a=card([piece(0,2,1,0),piece(0,2,-1,2)]); b=card([piece(0,2,0,2)])
        f=self.mean(a,b)[0][0]
        for x in (Q(0),Q(1,2),Q(1),Q(3,2),Q(2)):
            self.assertEqual(planner.value.at(f,x),(min(x,2-x)+2)/2)

    def test_integer_zero_stays_rational(self):
        f=self.mean(card([], [0]*9),card([], [0]*9))[1][0]
        self.assertTrue(all(type(x) is Q and x==0 for x in f))

    def test_lattice_intersection(self):
        a=card([], [0,None,2,3,4,5,6,7,8]); b=card([], [2,3,None,5,6,7,8,9,10])
        f=self.mean(a,b)[1][0]; self.assertEqual(f[:4],(Q(1),None,None,Q(4)))

    def test_forged_union_rejected(self):
        a=card([piece(0,1,0,0)]); b=card([piece(1,2,0,0)])
        with self.assertRaises(AssertionError): verification.verify_mean(card([piece(0,2,0,0)]),a,b)

    def test_wrong_weight_rejected(self):
        a=card([piece(0,2,0,2)]); b=card([piece(0,2,0,4)])
        with self.assertRaises(AssertionError): verification.verify_mean(card([piece(0,2,0,2)]),a,b)

class PrefixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks=[[{'edge':{'edge_id':str(h),'source_state':0,'target_state':0},'frames':[(0.,0.,0.,4.)]*4}] for h in range(24)]
        cls.terminal=card([piece(2,2,0,3)],[None]*8+[Q(3)])
        cls.result=planner.solve(cls.blocks,cls.terminal)

    def test_custom_terminal_does_not_reset_battery(self):
        expected=Q(3)+Q(1)/Q.from_float(.9)
        self.assertEqual(self.result['continuous_optimum_kwh'],expected)
        self.assertEqual(self.result['lattice_optimum_kwh'],expected)
        verification.verify_prefix(self.result,self.blocks,self.terminal)

    def test_wrong_custom_terminal_rejected(self):
        with self.assertRaises(AssertionError): verification.verify_prefix(self.result,self.blocks,card([]))

    def test_missing_edge_rejected(self):
        bad=deepcopy(self.result); bad['proof'][0]=[]
        with self.assertRaises(AssertionError): verification.verify_prefix(bad,self.blocks,self.terminal)

    def test_value_tamper_rejected(self):
        bad=deepcopy(self.result); bad['continuous_optimum_kwh']+=1
        with self.assertRaises(AssertionError): verification.verify_prefix(bad,self.blocks,self.terminal)

    def test_short_prefix_verified(self):
        for n in (1,3,7,23):
            result=planner.solve(self.blocks[:n],self.terminal)
            verification.verify_prefix(result,self.blocks[:n],self.terminal)
            self.assertEqual(result['continuous_optimum_kwh'],self.result['continuous_optimum_kwh'])

    def test_empty_prefix_has_no_actions(self):
        terminal=card([piece(1,1,0,7)],[None]*4+[Q(7)]+[None]*4)
        result=planner.solve([],terminal)
        verification.verify_prefix(result,[],terminal)
        self.assertEqual(result['proof'],[])
        self.assertEqual(result['continuous_optimum_kwh'],7)

    def test_beyond_natural_reveal_rejected(self):
        with self.assertRaises(ValueError):planner.solve(self.blocks+[self.blocks[0]],self.terminal)

    def test_wrong_processed_horizon_rejected(self):
        bad=deepcopy(self.result);bad['processed_hours']=bad['processed_hours'][1:]
        with self.assertRaises(AssertionError):verification.verify_prefix(bad,self.blocks,self.terminal)

class InformationTests(unittest.TestCase):
    def test_different_last_prefix_action_rejected(self):
        a={'thermal_states':[0]*49,'edge_ids':['x']*48,'battery_energy_kwh':[Q(1)]*193,'quarters':[{} for _ in range(192)]}
        b=deepcopy(a); b['quarters'][95]={'branch':'leak'}
        with self.assertRaises(AssertionError): record.same_prefix(a,b,24)

    def test_different_fork_stock_rejected(self):
        a={'thermal_states':[0]*49,'edge_ids':['x']*48,'battery_energy_kwh':[Q(1)]*193,'quarters':[{} for _ in range(192)]}
        b=deepcopy(a); b['battery_energy_kwh'][96]=Q(2)
        with self.assertRaises(AssertionError): common.same_prefix(a,b)

    def test_after_signal_actions_can_differ(self):
        a={'thermal_states':[0]*49,'edge_ids':['x']*48,'battery_energy_kwh':[Q(1)]*193,'quarters':[{} for _ in range(192)]}
        b=deepcopy(a);b['quarters'][12]={'branch':'known'}
        record.same_prefix(a,b,3)
        with self.assertRaises(AssertionError):record.same_prefix(a,b,4)

    def test_reveal_stock_must_be_common(self):
        a={'thermal_states':[0]*49,'edge_ids':['x']*48,'battery_energy_kwh':[Q(1)]*193,'quarters':[{} for _ in range(192)]}
        b=deepcopy(a);b['battery_energy_kwh'][12]=Q(2)
        with self.assertRaises(AssertionError):record.same_prefix(a,b,3)

    def test_future_metadata_excluded(self):
        hour={'start_utc':'a','end_utc':'b','outdoor_c':1,'internal_kw':0,'forecast_issued_utc':'future','forecast_outdoor_c':999,'scenario_id':'cold'}
        c={'case':{'hours':[hour]},'base_frames':[{'load':1}]*4}
        observed=common.observations(c)[0]
        self.assertEqual(set(observed),{'start_utc','end_utc','outdoor_c','internal_kw','base_frames'})

    def test_fork_reset_rejected(self):
        a={'battery_energy_kwh':[Q(1)],'thermal_states':[0]}; b={'battery_energy_kwh':[Q(2)],'thermal_states':[0]}
        with self.assertRaises(AssertionError): planner.join(a,b)

    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError): common.pairs([('a',1),('a',2)])

if __name__=='__main__': unittest.main()

