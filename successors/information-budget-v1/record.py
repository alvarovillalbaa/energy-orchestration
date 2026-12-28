"""Pin accepted dispatch policies and information-independent cost offsets."""
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'prior-accuracy-v1'
VERSION = 'en03/information-budget/1.0.0'
PINS = {'freeze.json':'a2580dbebbf52d5fd763857b6e37d5d2abdb500f7859406f674c7d844fa38f1d',
        'results/study.json':'4d3ff28dfb5a29907359006b3dd5fe2392d83f5b3c5130d07dd34d1665310e44',
        'results/audit.json':'f697f71d83fe4cc9bc284c4335670bcf621d6bcd6678be665f336ffe18104261'}


def module(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


old = module('_information_prior_record',PARENT/'record.py')
load,write,encoded,sha,need,digest = old.load,old.write,old.encoded,old.sha,old.need,old.digest
ARMS = old.ARMS


def checked(pin):
    path = HERE/'freeze.json'
    need(sha(path) == pin,'external freeze identity')
    freeze = load(path)
    need(freeze['version'] == VERSION and freeze['before_first_complete_matrix'] is True,'frozen study')
    old.old.verify_files(HERE,freeze['files_sha256'])
    old.old.verify_files(OWNER,load(HERE/'source-binding.json')['owner_files'])
    p = load(HERE/'protocol.json')
    need(p['version'] == VERSION and p['grid_limit_kw'] == 4,'fixed support')
    return p


def sources(independent=False):
    old.old.verify_files(PARENT,PINS)
    old.checked(PINS['freeze.json'])
    prior,proof = [load(PARENT/f'results/{n}.json') for n in ('study','audit')]
    need(prior['status'] == proof['status'] == 'PASS' and prior['freeze_sha256'] == proof['freeze_sha256'] ==
         PINS['freeze.json'] and proof['study_sha256'] == PINS['results/study.json'] and
         prior['counts'] == proof['counts'],'accepted prior study and audit')
    half,closure = old.sources()
    need(len(closure['posterior_cover']) == 59 and
         prior['two_kw_positive_cold_status'] == half['two_kW_positive_cold_prior_status'],'inherited support')
    if independent:
        previous = sys.modules['record']
        try:
            sys.modules['record'] = old
            curves,_ = old.reconstruct_source_curves(closure)
        finally:
            sys.modules['record'] = previous
    else:
        curves = {a:[tuple(map(Q,x)) for x in half['posterior_pieces'][a]] for a in ARMS}
    need(list(curves) == list(ARMS) and all(len(v)==7 for v in curves.values()),'complete seven-piece arms')
    pairs = {a:[(u,u+v) for _,_,u,v in nodes] for a,nodes in curves.items()}
    offsets = {a:(v[0][0],v[-1][1]) for a,v in pairs.items()}
    normalized = {a:[(x-offsets[a][0],y-offsets[a][1]) for x,y in endpoints] for a,endpoints in pairs.items()}
    model = normalized[ARMS[0]]
    need(normalized[ARMS[1]] == model and
         all(a<c and b>d for (a,b),(c,d) in zip(model,model[1:])),'identical ordered action losses')
    return prior,model,offsets


def priors(p,prior):
    return {key:Q(prior['slope_drops'][1][0]) if key == 'second_bend' else Q(key) for key in p['prior_roles']}


def header(pin,p,prior,offsets,proposals_sha):
    return {'status':'PASS','version':VERSION,'freeze_sha256':pin,'prior_pins':PINS,'proposals_sha256':proposals_sha,
            'units':p['units'],'limits':p['limits'],'state_offsets_kwh':offsets,'source_oracle_roles':prior['source_oracles'],
            'two_kw_positive_cold_status':prior['two_kw_positive_cold_status'],
            'new_dispatch_solves':0,'new_measurements':0,'physical_validation':False,'operating_authority':'none'}
