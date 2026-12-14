"""FND metadata/raw integrity checks; scientific acceptance remains with the audit."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER / 'docs/results/2026/11-18'
STAGE = OWNER / 'successors/continuous-import-optimum-v1.0.4'
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
from research_contracts import validate


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main(check):
    sys.path.insert(0, str(STAGE))
    import study
    study.check_freeze()
    analysis = json.loads((OUT / 'continuous-import-optimum-analysis.json').read_text())
    assert analysis['status'] == 'PASS'
    paths = {'freeze': STAGE / 'freeze.json', 'source-binding': STAGE / 'source-binding.json',
             'audit': STAGE / 'results/audit.json', 'analysis': OUT / 'continuous-import-optimum-analysis.json'}
    rows = []
    for name, payload in paths.items():
        target = OUT / ('continuous-import-optimum-' + name + '.artifact.json')
        if check: envelope = json.loads(target.read_text())
        else:
            envelope = {'schema_version': '0.1.0', 'project_id': 'EN-03',
                        'artifact_id': 'EN-03:continuous-import-optimum:1.0.4:' + name,
                        'artifact_type': 'ContinuousImportOptimum' + name.title().replace('-', ''),
                        'producer_version': study.VERSION, 'payload_path': str(payload.relative_to(OWNER)),
                        'payload_sha256': sha(payload), 'payload_schema': 'en03/continuous-import-optimum/' + name + '/1.0.4',
                        'evidence_class': 'derived', 'units': {'energy': 'kWh', 'power': 'kW', 'time': 'h'},
                        'provenance': {'created_at': datetime.now(timezone.utc).isoformat(),
                                       'producer_revision': 'sha256:' + sha(STAGE / 'freeze.json'),
                                       'source_refs': ['urn:sha256:' + sha(study.SOURCE / 'results/manifest.json'),
                                                       'urn:sha256:' + sha(STAGE / 'source-binding.json')],
                                       'parent_artifact_ids': []},
                        'limitations': ['Only the registered finite thermal graph and quarter-hour real-coefficient battery with known invented forcing.',
                                        'All six source certificates are reused in place; original resource and audit failures remain unchanged. No new confirmation.',
                                        'FND checks the envelope schema/semantics and raw payload integrity, not mathematical or physical truth; transitive certificates are checked by the domain audit.',
                                        'No empirical validation, continuous thermal optimum, actuation, publication, source export or fresh-install proof.']}
            errors = validate(envelope, 'artifact', root=OWNER)
            if errors: raise AssertionError(errors)
            with target.open('x') as handle: json.dump(envelope, handle, indent=2, sort_keys=True); handle.write('\n')
        errors = validate(envelope, 'artifact', root=OWNER)
        if errors: raise AssertionError(errors)
        assert envelope['payload_sha256'] == sha(payload) and envelope['producer_version'] == study.VERSION
        for field, value in [('payload_sha256', '0' * 64), ('payload_path', '../escape.json'), ('producer_version', 'main')]:
            altered = copy.deepcopy(envelope); altered[field] = value
            errors = validate(altered, 'artifact', root=OWNER)
            if not errors: raise AssertionError('tampered artifact accepted: ' + field)
            rows.append({'artifact': name, 'field': field, 'rejected': True, 'codes': sorted({e['code'] for e in errors})})
    source_manifest = study.records.decode((study.SOURCE / 'results/manifest.json').read_bytes())
    for row in source_manifest['conditions']:
        assert sha(study.SOURCE / 'results' / row['file']) == row['compressed_sha256']
    result = {'status': 'PASS', 'envelopes': len(paths), 'tamper_rejections': len(rows), 'checks': rows,
              'source_compressed_payload_hashes_reopened': len(source_manifest['conditions']),
              'domain_audit_sha256': sha(STAGE / 'results/audit.json'),
              'scope': 'FND 0.1.0 structure, metadata semantics and raw payload integrity only; no physical acceptance.'}
    raw = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
    target = OUT / 'continuous-import-optimum-fnd.json'
    if check: assert target.read_bytes() == raw
    else:
        with target.open('xb') as handle: handle.write(raw)
    print(json.dumps({key: result[key] for key in ('status', 'envelopes', 'tamper_rejections')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true')
    main(parser.parse_args().check)
