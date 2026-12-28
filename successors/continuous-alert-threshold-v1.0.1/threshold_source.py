"""Reopen the accepted likelihood and one-sided results without copying tapes."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'alert-false-positive-v1'
sys.path.insert(0,str(PARENT))
from false_positive_source import accepted, admitted, delayed, need, price
from posterior_lattice import root_gain
sys.path.pop(0)


def parents(p):
    common = delayed.lead_module().common
    pins = p['source_files_sha256']
    common.check_files(OWNER,pins)
    freeze = common.load(PARENT/'freeze.json')
    settings = common.load(PARENT/'protocol.json')
    common.check_files(PARENT,freeze['files_sha256'])
    study,audit = [common.load(PARENT/'results'/f'{n}.json') for n in ('study','audit')]
    receipt = common.load(OWNER/'docs/results/2026/11-25/alert-false-positive-verification.json')
    pin = pins['successors/alert-false-positive-v1/freeze.json']
    need(receipt['status']==study['status']==audit['status']=='PASS' and
         receipt['counts']==study['counts']==audit['counts'] and
         receipt['freeze_sha256']==study['freeze_sha256']==audit['freeze_sha256']==pin and
         freeze['before_first_calculation'] and freeze['version']==settings['version'],'bound likelihood lattice study')
    for n in ('study','audit'):
        need(receipt['scientific_sha256'][n]==pins[f'successors/alert-false-positive-v1/results/{n}.json'],
             'same certified likelihood artifact')
    need(p['hours']==settings['hours']==len(study['hours'])==25 and p['grid_limit_kw']==4,
         'complete original 4 kW timing roles')
    return settings,study


def first_segments(p,one_sided,study):
    a = Q(p['anchor']['effective_sensitivity'])
    components = []
    for one,two in zip(one_sided['hours'],study['hours'],strict=True):
        threshold = two['both_domain_cold_alert_threshold']
        if threshold is None:
            need(two['hour']==24 and one['continuous_threshold']['status']=='NO_GAIN','observed weather revelation')
            components.append(None)
            continue
        line,cover = next((seg,card) for seg,card in zip(one['lattice_cost_curve'],one['continuous_cover'],strict=True)
                          if seg[2]<0)
        start,stop,slope,intercept = line
        need(start==threshold and start<a<stop and slope*start+intercept==two['baseline_lattice_kwh'] and
             cover['status'] in ('IMMEDIATE_CURVE_LOWER_BOUND','THREE_AFFINE_CONTACTS') and
             one['continuous_threshold']['status']=='EXACT' and
             one['continuous_threshold']['infimum_positive_sensitivity']==threshold,
             'strict interior anchor in the first certified improving segment')
        components.append((start,stop,-slope))
    return components
