"""Complete presentation readback of the declared finite-support information study."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/finite-support-causal-v1'
OUT = OWNER / 'docs/results/2026/11-18'
FREEZE = 'bc919300136048b175271542fe6677344bc7a17d69aebdd03e2ea338f9478de1'
sys.path.insert(0, str(STAGE))
from common import checked, encoded, load, sha


def table(rows):
    text = io.StringIO(newline=''); writer = csv.DictWriter(text, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows); return text.getvalue().encode()


def analyze():
    checked(FREEZE); study = load(STAGE / 'results/study.json'); audit = load(STAGE / 'results/independent.json')
    assert study['status'] == audit['status'] == 'PASS' and study['freeze_sha256'] == audit['freeze_sha256'] == FREEZE
    assert audit['study_sha256'] == sha(STAGE / 'results/study.json')
    conditions = []
    for row in study['rows']:
        value = {key: row[key] for key in ('scenario_id', 'grid_limit_kw', 'arm', 'status', 'quarters')}
        value.update(identification_slot=row.get('identification_slot'), imported_energy_kwh_exact=str(row['imported_energy_kwh']) if 'imported_energy_kwh' in row else None,
                     imported_energy_kwh_decimal=float(row['imported_energy_kwh']) if 'imported_energy_kwh' in row else None,
                     inherited_oracle_energy_kwh_exact=str(row['inherited_oracle_optimum_kwh']) if 'inherited_oracle_optimum_kwh' in row else None,
                     trace_sha256=row.get('trace_sha256'))
        if 'imported_energy_kwh' in row: assert row['imported_energy_kwh'] == row['inherited_oracle_optimum_kwh']
        conditions.append(value)
    blind = []
    for row in study['blind_cases']:
        blind.append({'arm': row['arm'], 'grid_limit_kw': row['grid_limit_kw'], 'status': row['status'],
                      'support_cases': ';'.join(row['support_cases']), 'individual_infeasible_cases': ';'.join(row['individually_infeasible_cases']),
                      'common_first_heat_commands': len(row['common_first_heat_kw']), 'minimum_pairwise_heat_gap_kw_exact': str(row['minimum_pairwise_heat_gap_kw']),
                      'minimum_pairwise_heat_gap_kw_decimal': float(row['minimum_pairwise_heat_gap_kw'])})
    assert len(conditions) == 12 and len(blind) == 4
    data = {'finite-support-causal-conditions.csv': table(conditions), 'finite-support-causal-blind.csv': table(blind)}
    result = {'status': 'PASS', 'version': study['version'], 'counts': study['counts'], 'conditions': conditions, 'blind_cases': blind,
              'pins': {name: sha(STAGE / name) for name in ('freeze.json', 'results/study.json', 'results/independent.json')},
              'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'rows': 12 if name.endswith('conditions.csv') else 4} for name, raw in data.items()},
              'interpretation': 'Complete known finite-support library is prior information. Current-only lookup attainability is not forecast skill or robustness to new futures. Electric-blind obstruction concerns this same finite thermal graph only.',
              'all_attained_imports_equal_inherited_oracle_values': True, 'global_optimality_recomputed': False,
              'new_measurements': 0, 'new_untouched_holdout': False, 'physical_validation': False, 'operating_authority': 'none'}
    return result, conditions, blind, data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    result, conditions, blind, data = analyze(); data['finite-support-causal-analysis.json'] = encoded(result)
    for name, raw in data.items():
        path = OUT / name
        if args.check: assert path.read_bytes() == raw, path
        else:
            with path.open('xb') as stream: stream.write(raw)
    print({'status': 'PASS', 'conditions': len(conditions), 'blind_cases': len(blind), 'pins': result['pins']})
