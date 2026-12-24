"""Fatstack-specific presentation of all candidate CPU pairs; no acceptance cutoff."""
import argparse
import json
from pathlib import Path
from statistics import median

from dsp_lab.provenance import sha256, write_json

CAMPAIGN = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('cpu', type=Path)
    args = parser.parse_args()
    data = json.loads(args.cpu.read_text())
    assert data['status'] == 'complete'
    rows = []
    for case in data['cases']:
        ratios = case['cpu_ratios']
        rows.append({k: case[k] for k in ('candidate', 'workload', 'block', 'baseline')} | {
            'median_cpu_ratio': median(ratios), 'min_cpu_ratio': min(ratios),
            'max_cpu_ratio': max(ratios), 'pair_count': len(ratios)})
    write_json(CAMPAIGN/'coordinator/results/cpu-summary.json', {
        'source_sha256': sha256(args.cpu), 'source': str(args.cpu),
        'normalization': 'paired whole-callback process CPU; reference=1; no overhead subtraction',
        'claim': 'native measured ratios only; no numeric acceptance cutoff or MPC/listening result',
        'cases': rows})
    labels = {'quiet_bass': 'Quiet bass', 'busy_transients': 'Busy transients',
              'quiet_to_hot': 'Quiet → hot', 'silence_wake': 'Silence/wake'}
    lines = ['# Serial native CPU comparisons', '',
        'Each value is the median of the retained alternating pairs for the whole processing callback.',
        'A ratio of 1.00 uses the same process CPU as the stated baseline. These are',
        'macOS measurements, not MPC CPU-meter percentages or listening acceptance.', '',
        'All candidates request an 8× ceiling; they are private limiter-only prototypes.',
        'The first baseline includes island/history overhead. Released 1× is reported separately.', '']
    for baseline in ('1x', 'released1x', '2x', '4x', '8x'):
        for block in sorted({r['block'] for r in rows}):
            lines += [f'## Versus {baseline}, {block}-frame callbacks', '',
                      '| Candidate | '+' | '.join(labels.values())+' |',
                      '| --- | ---: | ---: | ---: | ---: |']
            for candidate in sorted({r['candidate'] for r in rows}):
                values = []
                for workload in labels:
                    selected = [r for r in rows if (r['candidate'], r['workload'], r['block'], r['baseline'])
                                == (candidate, workload, block, baseline)]
                    assert len(selected) == 1
                    values.append(f"{selected[0]['median_cpu_ratio']:.3f}×")
                lines.append('| '+candidate+' | '+' | '.join(values)+' |')
            lines.append('')
    lines += ['Raw individual pairs, timing distributions, load snapshots and commands remain',
              'in [the retained CPU record](results/candidate-cpu.json). Candidate quality and',
              '64×/128× reference convergence are in [the matching-input record](results/candidate-quality.json).', '']
    (CAMPAIGN/'coordinator/CPU.md').write_text('\n'.join(lines))
    print('Retained all candidate/baseline/block ratios; no promotion verdict assigned.')


if __name__ == '__main__':
    main()
