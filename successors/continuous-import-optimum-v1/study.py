"""Bounded exclusive capture/replay; condition failures are never infeasibility."""

import argparse
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import time

import inputs
import records

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]


def write_new(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)


def freeze():
    parent = inputs.inherited().predecessor()
    names = set(inputs.PINS) | set(parent.source_binding())
    names.update([inputs.SEAL, 'successors/joint-thermal-dispatch-v1/input-contract.json',
                  'successors/joint-thermal-dispatch-v1/freeze.json',
                  'successors/continuous-battery-feasibility-v1/protocol.json',
                  'successors/continuous-battery-feasibility-v1/freeze.json'])
    names.update(str(p.relative_to(OWNER)) for p in HERE.rglob('*') if p.is_file()
                 and p.suffix in ('.py', '.json', '.md') and 'results' not in p.parts and p.name != 'freeze.json')
    write_new(HERE / 'freeze.json', records.encoded({'version': 'en03/continuous-import-optimum/1.0.0',
        'owner_files': {p: inputs.sha(OWNER / p) for p in sorted(names)},
        'workspace_artifacts': {inputs.ADMISSION: inputs.ADMISSION_SHA}}))


def check_freeze():
    frozen = json.loads((HERE / 'freeze.json').read_text())
    for p, digest in frozen['owner_files'].items():
        if inputs.sha(OWNER / p) != digest: raise ValueError('frozen owner source/input changed: ' + p)
    for p, digest in frozen['workspace_artifacts'].items():
        if inputs.sha(inputs.WORKSPACE / p) != digest: raise ValueError('frozen producer artifact changed: ' + p)


def compute(logical_time, replay=False):
    import optimizer
    import value
    check_freeze()
    conditions, binding = inputs.load(logical_time)
    parent = inputs.inherited(); old = parent.predecessor()
    start = time.monotonic(); receipts = []; errors = 0; compressed_bytes = 0
    for index, condition in enumerate(conditions):
        print(json.dumps({'condition': index, 'scenario': condition['scenario_id'], 'grid': condition['grid_limit_kw'], 'state': 'RUNNING'}), flush=True)
        data = {'scenario_id': condition['scenario_id'], 'grid_limit_kw': condition['grid_limit_kw']}
        try:
            if time.monotonic() - start > 900: raise TimeoutError('primary phase 900 s budget')
            result = optimizer.solve(condition['blocks'], progress=lambda message: print(json.dumps({'condition': index, **message}), flush=True))
            data['result'] = result; data['arms'] = {}
            for name, lattice in [('continuous_inventory', False), ('quarter_kwh_lattice', True)]:
                w = optimizer.reconstruct(result, condition['blocks'],
                    lambda frame, before, after: parent.selected_action(old.Frame(**frame), before, after), lattice=lattice)
                thermal = old.replay_thermal_path(condition['case'], w) if w is not None else None
                if thermal is not None and not thermal['valid']: raise AssertionError('carried thermal path verification failed')
                data['arms'][name] = {'status': 'optimal' if w is not None else 'infeasible',
                                      'witness': w, 'thermal_replay': thermal}
            data['status'] = 'computed'
        except Exception as error:
            errors += 1; data.update(status='error', error={'type': type(error).__name__, 'reason': str(error)})
            if isinstance(error, optimizer.ConditionError): data['partial_certificate'] = error.partial
        raw, zipped = records.compressed(data)
        compressed_bytes += len(zipped)
        if compressed_bytes > 8 * 1024 ** 2: raise RuntimeError('compressed scientific artifact budget exceeded')
        filename = f'condition-{index}.json.gz'; path = HERE / 'results' / filename
        if replay:
            if gzip.decompress(path.read_bytes()) != raw: raise AssertionError('first condition scientific bytes differ')
        else: write_new(path, zipped)
        receipt = {'scenario_id': condition['scenario_id'], 'grid_limit_kw': condition['grid_limit_kw'],
                   'file': filename, 'status': data['status'], 'canonical_sha256': records.sha(raw),
                   'compressed_sha256': records.sha(path.read_bytes())}
        if data['status'] == 'computed':
            receipt['continuous_optimum_kwh'] = data['result']['continuous_optimum_kwh']
            receipt['lattice_optimum_kwh'] = data['result']['lattice_optimum_kwh']
        receipts.append(receipt)
        print(json.dumps({'condition': index, 'state': data['status'], 'compressed_bytes': len(zipped)}), flush=True)
        value.stage_parts.cache_clear(); value.lattice_costs.cache_clear()
    manifest = {'version': 'en03/continuous-import-optimum/1.0.0', 'freeze_sha256': inputs.sha(HERE / 'freeze.json'),
                'status': 'PASS' if errors == 0 and len(receipts) == 6 else 'FAIL',
                'conditions': receipts, 'scheduled_conditions': 6, 'error_conditions': errors,
                'input_binding': binding, 'compressed_scientific_bytes': sum((HERE / 'results' / r['file']).stat().st_size for r in receipts),
                'physical_validation': False, 'new_measurements': 0, 'new_untouched_holdout': False,
                'control_authority': 'none', 'full_original_native_replay_executed': False}
    path = HERE / 'results/manifest.json'; raw = records.encoded(manifest)
    if replay:
        if path.read_bytes() != raw: raise AssertionError('first manifest bytes differ')
    else: write_new(path, raw)
    if errors: raise RuntimeError('retained condition errors; no complete optimality claim')
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('freeze', 'capture', 'audit', 'replay-study', 'replay-audit'))
    parser.add_argument('--logical-time')
    args = parser.parse_args()
    if args.mode == 'freeze': freeze(); print(inputs.sha(HERE / 'freeze.json')); return
    if args.logical_time is None: parser.error('explicit logical research decision time required')
    try:
        if args.mode in ('capture', 'replay-study'):
            result = compute(args.logical_time, replay=args.mode == 'replay-study')
        else:
            check_freeze()
            import audit
            result = audit.audit(args.logical_time)
            path = HERE / 'results/audit.json'; raw = records.encoded(result)
            if args.mode == 'replay-audit':
                if path.read_bytes() != raw: raise AssertionError('independent audit bytes differ')
            else: write_new(path, raw)
    except Exception as error:
        path = HERE / 'results' / (args.mode + '-first-failure.json')
        if not path.exists(): write_new(path, records.encoded({'phase': args.mode, 'type': type(error).__name__, 'reason': str(error)}))
        raise
    print(json.dumps({'mode': args.mode, 'status': result['status']}), flush=True)


if __name__ == '__main__': main()
