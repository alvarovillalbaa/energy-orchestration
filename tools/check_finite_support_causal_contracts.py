"""Existing FND-01 schema and raw integrity, not causal generalization proof."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/finite-support-causal-v1'
OUT = OWNER / 'docs/results/2026/11-18'
sys.path.insert(0, str(STAGE))
from common import VERSION, checked, encoded, load, sha
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
from research_contracts import validate

FREEZE = 'bc919300136048b175271542fe6677344bc7a17d69aebdd03e2ea338f9478de1'


def main(check):
    checked(FREEZE); assert load(OUT / 'finite-support-causal-analysis.json')['status'] == 'PASS'
    payloads = {'freeze': STAGE / 'freeze.json', 'source-binding': STAGE / 'source-binding.json', 'study': STAGE / 'results/study.json',
                'audit': STAGE / 'results/independent.json', 'analysis': OUT / 'finite-support-causal-analysis.json'}
    rejections = []
    for name, path in payloads.items():
        target = OUT / ('finite-support-causal-' + name + '.artifact.json')
        if check: record = load(target)
        else:
            record = {'schema_version': '0.1.0', 'artifact_id': 'EN-03:finite-support-causal:1.0.0:' + name, 'project_id': 'EN-03',
                      'artifact_type': 'FiniteSupportCausal' + name.title().replace('-', ''), 'producer_version': VERSION,
                      'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': sha(path), 'payload_schema': 'en03/finite-support-causal-' + name + '/1.0.0',
                      'evidence_class': 'derived', 'units': {'energy': 'kWh', 'power': 'kW', 'temperature': 'degC'},
                      'provenance': {'created_at': datetime.now(timezone.utc).isoformat(), 'producer_revision': 'sha256:' + FREEZE,
                                     'source_refs': ['urn:sha256:' + sha(STAGE / 'source-binding.json')], 'parent_artifact_ids': []},
                      'limitations': ['Same exposed finite support with complete prior policy library. No new unknown future,measurement,untouched holdout or forecast-skill result.',
                                      'Current-only execution replays inherited optima;global Bellman and full thermal equation certificates are bound prior evidence rather than newly recomputed.',
                                      'Thermal-blind first-command obstruction applies to this finite graph and information contract,not general continuous thermal control or a physical plant.',
                                      'Standalone exact-coefficient research runtime is not native continuous Simulator execution or actuation. No safety,operating,physical or empirical authority.',
                                      'FND checks metadata and raw-byte integrity only,not source authenticity,physical validity or generalization.',
                                      'No source-copy export,fresh installation,dependency or infrastructure change,publication or recovered-laptop integration.']}
            errors = validate(record, 'artifact', root=OWNER)
            if errors: raise AssertionError(errors)
            with target.open('xb') as stream: stream.write(encoded(record))
        errors = validate(record, 'artifact', root=OWNER)
        if errors: raise AssertionError(errors)
        assert record['payload_sha256'] == sha(path) and record['producer_version'] == VERSION
        for field, value in [('payload_sha256', '0' * 64), ('payload_path', '../escape.json'), ('producer_version', 'main')]:
            altered = deepcopy(record); altered[field] = value; errors = validate(altered, 'artifact', root=OWNER); assert errors
            rejections.append({'artifact': name, 'field': field, 'codes': sorted({e['code'] for e in errors})})
    result = {'status': 'PASS', 'envelopes': len(payloads), 'tamper_rejections': len(rejections), 'checks': rejections,
              'scope': 'FND-01 schema/semantics and raw integrity only', 'fresh_installation': False, 'physical_validation': False}
    target = OUT / 'finite-support-causal-fnd.json'
    if check: assert target.read_bytes() == encoded(result)
    else:
        with target.open('xb') as stream: stream.write(encoded(result))
    print({key: result[key] for key in ('status', 'envelopes', 'tamper_rejections')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); main(parser.parse_args().check)
