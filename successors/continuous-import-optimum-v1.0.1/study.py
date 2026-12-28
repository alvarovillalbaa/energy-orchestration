"""Identical optimizer, bounded pooled storage and independent audit entry point."""

import argparse
import gzip
import json
from pathlib import Path
import time

import bindings
import storage

HERE = Path(__file__).resolve().parent
records = bindings.module('records')


def write_new(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)


def freeze():
    if bindings.sha(bindings.PARENT / 'freeze.json') != bindings.PINS['freeze.json']:
        raise ValueError('original freeze changed')
    parent = json.loads((bindings.PARENT / 'freeze.json').read_text())
    files = dict(parent['owner_files'])
    files['successors/continuous-import-optimum-v1/freeze.json'] = bindings.PINS['freeze.json']
    files.update({str(p.relative_to(bindings.OWNER)): bindings.sha(p) for p in (bindings.PARENT / 'results').glob('*') if p.is_file()})
    files.update({str(p.relative_to(bindings.OWNER)): bindings.sha(p) for p in HERE.rglob('*')
                  if p.is_file() and p.suffix in ('.py', '.md', '.json') and 'results' not in p.parts and p.name != 'freeze.json'})
    write_new(HERE / 'freeze.json', records.encoded({'version': 'en03/continuous-import-optimum/1.0.1',
        'owner_files': files, 'workspace_artifacts': parent['workspace_artifacts']}))


def check_freeze():
    frozen = json.loads((HERE / 'freeze.json').read_text())
    for p, digest in frozen['owner_files'].items():
        if bindings.sha(bindings.OWNER / p) != digest: raise ValueError('frozen source or retained parent result changed: ' + p)
    for p, digest in frozen['workspace_artifacts'].items():
        if bindings.sha(bindings.OWNER.parent / p) != digest: raise ValueError('frozen producer payload changed')


def compute(logical_time, replay=False):
    optimizer = bindings.module('optimizer'); value = bindings.module('value'); inputs = bindings.module('inputs')
    conditions, binding = inputs.load(logical_time); parent = inputs.inherited(); old = parent.predecessor()
    receipts = []; errors = total_bytes = 0; start = time.monotonic()
    for index, condition in enumerate(conditions):
        print(json.dumps({'condition': index, 'state': 'RUNNING'}), flush=True)
        data = {'scenario_id': condition['scenario_id'], 'grid_limit_kw': condition['grid_limit_kw']}
        try:
            if time.monotonic() - start > 900: raise TimeoutError('primary phase 900 s budget')
            result = optimizer.solve(condition['blocks'], progress=lambda m: print(json.dumps({'condition': index, **m}), flush=True))
            data['result'] = result; data['arms'] = {}
            for name, lattice in [('continuous_inventory', False), ('quarter_kwh_lattice', True)]:
                witness = optimizer.reconstruct(result, condition['blocks'],
                    lambda frame, before, after: parent.selected_action(old.Frame(**frame), before, after), lattice=lattice)
                thermal = old.replay_thermal_path(condition['case'], witness) if witness is not None else None
                if thermal is not None and not thermal['valid']: raise AssertionError('carried thermal witness failed')
                data['arms'][name] = {'status': 'optimal' if witness is not None else 'infeasible',
                                      'witness': witness, 'thermal_replay': thermal}
            data['status'] = 'computed'
        except Exception as error:
            errors += 1; data.update(status='error', error={'type': type(error).__name__, 'reason': str(error)})
            if isinstance(error, optimizer.ConditionError): data['partial_certificate'] = error.partial
        canonical, pooled, compressed = storage.compressed(data)
        retained = bindings.PARENT / f'results/condition-{index}.json.gz'
        if retained.exists() and gzip.decompress(retained.read_bytes()) != canonical:
            raise AssertionError('retained v1 scientific values changed')
        total_bytes += len(compressed)
        if total_bytes > storage.MAX_COMPRESSED: raise RuntimeError('successor compressed scientific artifact budget exceeded')
        filename = f'condition-{index}.json.xz'; path = HERE / 'results' / filename
        if replay:
            _, stored_pool, stored_data = storage.read(path)
            if stored_pool != pooled or records.encoded(stored_data) != canonical: raise AssertionError('scientific replay differs')
        else: write_new(path, compressed)
        receipt = {'scenario_id': condition['scenario_id'], 'grid_limit_kw': condition['grid_limit_kw'], 'file': filename,
                   'status': data['status'], 'compressed_sha256': bindings.sha(path), 'pool_sha256': records.sha(pooled),
                   'canonical_scientific_sha256': records.sha(canonical)}
        if data['status'] == 'computed':
            receipt.update(continuous_optimum_kwh=data['result']['continuous_optimum_kwh'],
                           lattice_optimum_kwh=data['result']['lattice_optimum_kwh'])
        receipts.append(receipt)
        print(json.dumps({'condition': index, 'state': data['status'], 'compressed_bytes': path.stat().st_size}), flush=True)
        value.stage_parts.cache_clear(); value.lattice_costs.cache_clear()
    manifest = {'version': 'en03/continuous-import-optimum/1.0.1', 'freeze_sha256': bindings.sha(HERE / 'freeze.json'),
                'optimizer_source_sha256': bindings.PINS['optimizer.py'], 'value_source_sha256': bindings.PINS['value.py'],
                'status': 'PASS' if errors == 0 and len(receipts) == 6 else 'FAIL', 'error_conditions': errors,
                'conditions': receipts, 'input_binding': binding, 'pool_format': storage.FORMAT,
                'compressed_scientific_bytes': sum((HERE / 'results' / r['file']).stat().st_size for r in receipts),
                'physical_validation': False, 'new_measurements': 0, 'control_authority': 'none',
                'retained_v1_canonical_values_unchanged': True}
    raw = records.encoded(manifest); path = HERE / 'results/manifest.json'
    if replay:
        if path.read_bytes() != raw: raise AssertionError('manifest scientific replay differs')
    else: write_new(path, raw)
    if errors: raise RuntimeError('condition errors retained; no complete optimum claim')
    return manifest


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('freeze', 'capture', 'audit', 'replay-study', 'replay-audit'))
    parser.add_argument('--logical-time'); args = parser.parse_args()
    if args.mode == 'freeze': freeze(); print(bindings.sha(HERE / 'freeze.json')); return
    if args.logical_time is None: parser.error('explicit logical research timestamp required')
    check_freeze()
    try:
        if args.mode in ('capture', 'replay-study'): result = compute(args.logical_time, replay=args.mode == 'replay-study')
        else:
            import auditor
            result = auditor.audit(args.logical_time); path = HERE / 'results/audit.json'; raw = records.encoded(result)
            if args.mode == 'replay-audit':
                if path.read_bytes() != raw: raise AssertionError('independent audit replay differs')
            else: write_new(path, raw)
    except Exception as error:
        path = HERE / 'results' / (args.mode + '-first-failure.json')
        if not path.exists(): write_new(path, records.encoded({'phase': args.mode, 'type': type(error).__name__, 'reason': str(error)}))
        raise
    print(json.dumps({'mode': args.mode, 'status': result['status']}), flush=True)


if __name__ == '__main__': main()
