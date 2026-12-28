"""Immutable known-support current-only policy construction and exact replay."""

import argparse
from datetime import datetime, timezone

from common import HERE, OWNER, ROOT, VERSION, checked, digest, encoded, load, sha, source_views, write
from experiment import blind_certificate, compile_bank, execute


def seal():
    from common import check_files
    source = load(HERE / 'source-binding.json'); check_files(OWNER, source['owner_files']); check_files(ROOT, source['workspace_artifacts'])
    files = sorted(p for p in HERE.rglob('*') if p.is_file() and 'results' not in p.relative_to(HERE).parts and '__pycache__' not in p.parts and p.name != 'freeze.json')
    write(HERE / 'freeze.json', {'version': VERSION, 'recorded_at': datetime.now(timezone.utc).isoformat(), 'files_sha256': {str(p.relative_to(HERE)): sha(p) for p in files}})


def calculate(settings):
    views = source_views(settings); rows = []; blind = []; banks = {}
    for arm in settings['arms']:
        bank = compile_bank(views, arm, settings); banks[arm] = digest(bank)
        for condition, view in views:
            try: row = execute(condition, view, arm, bank, settings)
            except Exception as error: row = {'scenario_id': view['scenario_id'], 'grid_limit_kw': view['grid_limit_kw'], 'arm': arm, 'status': 'COMPUTATION_FAILED', 'error_type': type(error).__name__, 'error': str(error)}
            rows.append(row)
        for grid in (4., 2.): blind.append(blind_certificate(views, arm, grid))
    passed = len(rows) == settings['runtime_rows'] and len(blind) == settings['blind_information_rows'] and all(r['status'] != 'COMPUTATION_FAILED' for r in rows)
    return {'version': VERSION, 'status': 'PASS' if passed else 'FAIL', 'rows': rows, 'blind_cases': blind, 'compiled_bank_sha256': banks,
            'counts': {'scheduled_runtime_rows': len(rows), 'attained_optima': sum(r['status'] == 'ATTAINED_FINITE_SUPPORT_OPTIMUM' for r in rows),
                       'source_infeasible_rows': sum(r['status'] == 'SOURCE_INFEASIBLE' for r in rows), 'executed_quarters': sum(r.get('quarters', 0) for r in rows),
                       'held_thermal_commands': sum(r.get('thermal_commands', 0) for r in rows), 'blind_cases': len(blind),
                       'new_first_command_information_obstructions': sum(r['status'] == 'NO_COMMON_FIRST_GRAPH_HEAT_COMMAND' for r in blind)},
            'known_complete_finite_support_is_predeployment_information': True, 'new_unknown_future_branch': False,
            'new_measurements': 0, 'new_untouched_holdout': False, 'physical_validation': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('seal', 'capture', 'audit', 'replay', 'audit-replay'))
    parser.add_argument('--freeze-sha256'); parser.add_argument('--study-sha256'); parser.add_argument('--audit-sha256'); args = parser.parse_args()
    if args.mode == 'seal': seal(); print(sha(HERE / 'freeze.json')); return
    settings = checked(args.freeze_sha256)
    if args.mode in ('capture', 'replay'):
        if args.mode == 'capture': write(HERE / 'results/capture-attempt.json', {'version': VERSION, 'freeze_sha256': args.freeze_sha256, 'started_at': datetime.now(timezone.utc).isoformat()})
        elif sha(HERE / 'results/study.json') != args.study_sha256: raise ValueError('external study mismatch')
        result = calculate(settings); result['freeze_sha256'] = args.freeze_sha256; target = HERE / 'results/study.json'
    else:
        if sha(HERE / 'results/study.json') != args.study_sha256: raise ValueError('external study mismatch')
        if args.mode == 'audit-replay' and sha(HERE / 'results/independent.json') != args.audit_sha256: raise ValueError('external audit mismatch')
        from audit import audit
        result = audit(settings, load(HERE / 'results/study.json')); result.update(freeze_sha256=args.freeze_sha256, study_sha256=args.study_sha256)
        target = HERE / 'results/independent.json'
    if args.mode.endswith('replay'):
        if target.read_bytes() != encoded(result): raise ValueError('exact replay mismatch')
    else: write(target, result)
    print({'mode': args.mode, 'status': result['status'], 'sha256': sha(target)})
    if result['status'] != 'PASS': raise SystemExit(1)


if __name__ == '__main__': main()
