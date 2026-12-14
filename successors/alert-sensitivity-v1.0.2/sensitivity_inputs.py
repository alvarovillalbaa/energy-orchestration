"""Load the matched forward graph and accepted scalar source certificates."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'delayed-alert-v1'
sys.path.insert(0,str(PARENT))
import source as delayed
import propagate
sys.path.pop(0)


def need(condition,message):
    if not condition:
        raise ValueError(message)


def input_data(p):
    lead = delayed.lead_module()
    common = lead.common
    for n,digest in p['source_files_sha256'].items():
        need(delayed.sha(OWNER/n)==digest,'accepted source '+n)
    prior_pin = p['source_files_sha256']['successors/delayed-alert-v1/freeze.json']
    prior = delayed.checked(prior_pin)
    earlier = common.load(PARENT/'results/study.json')
    audit = common.load(PARENT/'results/audit.json')
    need(earlier['status']==audit['status']=='PASS' and
         earlier['freeze_sha256']==audit['freeze_sha256']==prior_pin and earlier['counts']==audit['counts'],
         'same accepted delayed study')
    need(prior['expected_channels']==p['source_channels'] and prior['reveal_hour_max']+1==p['source_report_hours']
         and prior['prior_cold']==p['prior_cold']=='1/2' and prior['grids_kw']==[p['grid_limit_kw'],p['negative_grid_limit_kw']],
         'same dimensions and priors')
    lead_pin = prior['source_files_sha256']['successors/lead-time-v1/freeze.json']
    by,_,_,admission,paths = lead.sources(lead.checked(lead_pin))
    blocks = by['heating-mild',4]['blocks'][:24]
    cold,warm = (delayed.layers(paths[4,f'heating-{key}']) for key in ('cold','warm'))
    need(all(common.scalar(paths[2,'heating-cold'],arm) is None for arm in delayed.ARMS),
         'infeasible cold support remains at 2 kW')
    closure = delayed.accepted(delayed.CLOSURE)
    noise = delayed.accepted(delayed.RESOURCE)
    need(closure['all_posterior_weights_globally_resolved'] and noise['composition_admission']==admission,
         'source immediate posterior curve')
    root_cold = [common.scalar(paths[4,'heating-cold'],arm) for arm in delayed.ARMS]
    old = {(r['reveal_hour'],r['arm'],r['cold_alert_sensitivity']):r['import_kwh']
           for r in earlier['frontier'] if r['grid_limit_kw']==4}
    need(len(old)==2*p['source_report_hours']*p['source_channels'],'all prior scalar values preserved')
    need(all(len({old[h,arm,Q(0)] for h in range(p['source_report_hours'])})==1
             for arm in delayed.ARMS),'no-alert baseline does not depend on report time')
    domain = common.bindings.module('value')
    f,_ = propagate.forward(blocks,domain)
    need([common.digest(row) for row in f]==earlier['prefix_layer_sha256'],'original forward layers')
    return {'lead':lead,'common':common,'domain':domain,'blocks':blocks,'forward':f,'cold':cold,'warm':warm,
            'root_cold':root_cold,'previous':old,'closure':closure,'source_2kw_negatives':earlier['counts']['infeasible_support_rows']}


def posterior(alpha):
    return (1-alpha)/(2-alpha)


def sensitivity(q):
    return (1-2*q)/(1-q)
