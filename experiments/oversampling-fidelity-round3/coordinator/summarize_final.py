"""Consolidate the declared Fatstack matrices without filtering failed profiles."""
import argparse
import json
from pathlib import Path
from statistics import median
from dsp_lab.provenance import sha256, write_json


def load(path):
    data = json.loads(path.read_text())
    if data.get('status') not in {'complete', 'measured'}:
        raise ValueError('Incomplete evidence: ' + str(path))
    return data


def matrix(folder, label):
    cpu_path, quality_path = folder / 'cpu.json', folder / 'quality.json'
    data, quality = load(cpu_path), load(quality_path)
    keys = ('candidate', 'workload', 'block', 'ceiling')
    quality_by_key = {tuple(r[k] for k in keys): r for r in quality['cases']}
    rows = []
    for case in data['cases']:
        ratios = case['cpu_ratios']
        check = quality_by_key[tuple(case[k] for k in keys)]['metrics']
        rows.append({**{k: case[k] for k in (*keys, 'baseline')},
                     'paired_cpu_ratio_median': median(ratios),
                     'paired_cpu_ratio_min': min(ratios), 'paired_cpu_ratio_max': max(ratios),
                     'pair_count': len(ratios),
                     'own_selected_factor_screen_pass': check['screen_pass'],
                     'own_selected_factor_unequal_words': check['unequal_float_words'],
                     'own_selected_factor_residual_rms_dbfs': check['residual_rms_dbfs'],
                     'own_selected_factor_residual_peak_dbfs': check['residual_peak_dbfs']})
    return {'label': label, 'comparison_count': len(rows),
            'pair_count': sum(r['pair_count'] for r in rows),
            'quality_record_count': len(quality['cases']),
            'quality_screen_pass_count': sum(r['metrics']['screen_pass'] for r in quality['cases']),
            'cpu_path': str(cpu_path), 'cpu_sha256': sha256(cpu_path),
            'quality_path': str(quality_path), 'quality_sha256': sha256(quality_path),
            'rows': rows}


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ['tournament', 'matrix', 'fresh', 'tails128', 'tails511', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh summary required')
    matrices = [matrix(args.tournament, 'reused original profiles; cost controls and corrected candidates'),
                matrix(args.matrix, 'primary original profiles; corrected candidates; all selected factors and fixed baselines'),
                matrix(args.fresh, 'all seven frozen093 profiles; corrected8x; failures retained')]
    tails = []
    for folder in [args.tails128, args.tails511]:
        path = folder / 'summary.json'
        data = load(path)
        tails.append({'path': str(path), 'sha256': sha256(path), 'block': data['block'], 'cases': data['cases']})
    write_json(args.output, {'status': 'complete', 'statistic': 'Median of individual paired candidate/reference native Run.process CPU ratios. Min/max describe the retained small paired sample, not confidence or audibility bounds.',
                            'matrices': matrices, 'callback_observations': tails,
                            'comparison_count': sum(m['comparison_count'] for m in matrices),
                            'pair_count': sum(m['pair_count'] for m in matrices),
                            'promotion_status': 'not established',
                            'limits': ['Repeated baselines and reused inputs are not independent experiments or listening trials.',
                                       'Own-selected-factor waveform screens are separate from fidelity over1x and from actual released full-core oversampling.',
                                       'Native study arithmetic is contraction-off; SDK-default ARM build receipts do not establish target execution or parity.',
                                       'Clocked native Run.process includes host input deinterleaving, peak scanning, plugin processing/internal copies and mode accounting. Setup, host OUTPUT interleaving, UI and application work are excluded; no overhead subtraction.',
                                       'Callback quantiles are separate single-capture observations, not paired speed evidence or MPC worst-case execution times.',
                                       'No numerical CPU or hearing threshold is approved; all adverse cold, warm, fullband,8k and44.1k cases remain.'],
                            'recipe_sha256': sha256(Path(__file__))})
    for entry in matrices:
        print(entry['label'], entry['comparison_count'], 'comparisons;', entry['quality_screen_pass_count'], '/', entry['quality_record_count'], 'screens')


if __name__ == '__main__':
    main()
