"""Bind the original report support, topology and certified one-sided edge."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'alert-sensitivity-v1.0.2'
sys.path.insert(0,str(PARENT))
from sensitivity_inputs import delayed, input_data, need
from lattice import hull, price
sys.path.pop(0)


def accepted(p):
    common = delayed.lead_module().common
    pins = p['source_files_sha256']
    common.check_files(OWNER,pins)
    freeze = common.load(PARENT/'freeze.json')
    earlier = common.load(PARENT/'protocol.json')
    common.check_files(PARENT,freeze['files_sha256'])
    report,audit,finite = [common.load(PARENT/'results'/f'{name}.json') for name in ('study','audit','lattice')]
    receipt = common.load(OWNER/'docs/results/2026/11-25/alert-sensitivity-verification.json')
    parent_pin = pins['successors/alert-sensitivity-v1.0.2/freeze.json']
    need(receipt['status']==audit['status']==report['status']=='PASS' and
         report['counts']==audit['counts']==receipt['counts'] and
         all(r['freeze_sha256']==parent_pin for r in (receipt,report,audit,finite)) and
         freeze['before_first_complete_matrix'] and freeze['version']==earlier['version'] and
         freeze['source_files_sha256']==earlier['source_files_sha256'],'same accepted one-sided sensitivity study')
    for name in ('study','audit'):
        need(receipt['scientific_sha256'][name]==pins[f'successors/alert-sensitivity-v1.0.2/results/{name}.json'],
             'same certified one-sided artifact')
    key = 'successors/alert-sensitivity-v1.0.2/results/lattice.json'
    need(receipt['files_sha256'][f'{OWNER.name}/{key}']==pins[key],'same certified lattice payload')
    need(p['hours']==earlier['source_report_hours']==len(report['hours'])==len(finite['curves']) and
         p['prior_cold']==earlier['prior_cold']=='1/2','same original timing and half prior')
    return report,finite['curves'],earlier


def admitted(p):
    report,curves,settings = accepted(p)
    data = input_data(settings)
    need(len(data['blocks'])+1==len(data['forward'])==p['hours'],'same complete report history')
    return report,curves,data


def roots(data):
    result = {}
    cover = data['closure']['posterior_cover']
    k = data['domain'].GRID.index(Q(1))
    for arm in delayed.ARMS:
        segments = [r for r in cover if r['arm']==arm]
        need(all(r['maximum_gap_kwh']==0 and r['lower_intercept']==r['upper_intercept'] and
                 r['lower_slope']==r['upper_slope'] for r in segments),'accepted exact root posterior class')
        curve = tuple((r['left'],r['right'],r['lower_slope'],r['lower_intercept']) for r in segments)
        need(curve[0][0]==0 and curve[-1][1]==1 and all(a[1]==b[0] for a,b in zip(curve,curve[1:])),
             'complete supported posterior root')
        for q,key in ((Q(0),'warm'),(Q(1),'cold')):
            layer = data[key][0]
            if arm==delayed.ARMS[0]:
                oracle = min(m+b for lo,hi,m,b in layer[0][0] if lo<=1<=hi)
            else:
                oracle = layer[1][0][k]
            need(oracle==price(curve,q),'certain report matches the separate root oracle')
        result[arm] = curve
    return result
