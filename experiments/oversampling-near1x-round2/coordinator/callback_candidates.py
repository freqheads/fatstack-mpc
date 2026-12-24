"""Fatstack matched warm-schedule quality and observed callback tails.

Reuse worker081's tested ABI adapter and DSP Lab clocks/workspace/provenance.
Raw callback observations remain local; audio outputs are disposable.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

CAMPAIGN = Path(__file__).resolve().parents[1]
ROOT = CAMPAIGN.parents[1]
spec = importlib.util.spec_from_file_location('cpu_recipe002', CAMPAIGN.parent/'adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--quiet-window-confirmed', action='store_true')
    parser.add_argument('--untimed', action='store_true')
    parser.add_argument('--callbacks', type=int, default=1500)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.untimed and not args.quiet_window_confirmed:
        parser.error('timings require the scheduled serial window')
    if args.callbacks < 1:
        parser.error('positive callback count required')
    if args.output.exists():
        parser.error('output must be a fresh directory')
    args.output.mkdir(parents=True)
    x, controls = recipe.workload('quiet_bass', 48000)
    x[30000:42000] *= 100
    host = Path('/private/tmp/fatstack-swarm-081/host')
    candidates = {
        'current_auto': (Path('/private/tmp/fatstack-stable-island-final/auto.dylib'), 3),
        'knee_hoist': (Path('/private/tmp/fatstack-r2-knee-hoist/auto.dylib'), 3),
        'bounded_proxy': (Path('/private/tmp/fatstack-r2-bounded-proxy/auto.dylib'), 3),
        'uniform_clip': (Path('/private/tmp/fatstack-r2-uniform-clip/auto.dylib'), 3),
        'output_copy': (Path('/private/tmp/fatstack-r2-060/auto.dylib'), 3),
        'fixed8': (Path('/private/tmp/fatstack-stable-island-final/island.dylib'), 3),
        'fixed1': (Path('/private/tmp/fatstack-stable-island-final/island.dylib'), 0),
    }
    results, audio = {}, {}
    with audio_workspace() as scratch:
        for name, (binary, policy) in candidates.items():
            raw = args.output/f'{name}.jsonl'
            trace_path = args.output/f'{name}-trace.json'
            output = scratch/f'{name}.f32'
            command = [str(host), str(binary), '48000', '128', *map(str, controls),
                       str(policy), str(len(x)), str(args.callbacks), str(raw), str(output),
                       str(int(not args.untimed)), str(trace_path)]
            subprocess.run(command, input=x.tobytes(), check=True, capture_output=True)
            audio[name] = np.fromfile(output, dtype='<f4').reshape(-1, 2)
            rows = [json.loads(line) for line in raw.read_text().splitlines()]
            summary = {
                'binary_sha256': sha256(binary), 'command': command,
                'raw_path': str(raw), 'raw_sha256': sha256(raw),
                'output_sha256': sha256(output), 'audio_retained': False,
                'trace': json.loads(trace_path.read_text()),
                'replay_callbacks': sum(row['replayed_frames'] > 0 for row in rows),
                'observed_replay_frames': sum(row['replayed_frames'] for row in rows),
            }
            if not args.untimed:
                for key in ('wall_seconds', 'cpu_seconds'):
                    summary[key] = dict(zip(('p50', 'p95', 'p99', 'max'), map(float,
                        np.quantile([row[key] for row in rows], [.5, .95, .99, 1]))))
                summary['max_observed_wall_deadline_ratio'] = max(
                    row['wall_seconds']/(row['frames']/48000) for row in rows)
                summary['worst_wall_events'] = sorted(rows, key=lambda row: row['wall_seconds'], reverse=True)[:10]
                replay = [row for row in rows if row['replayed_frames']]
                summary['worst_replay_event'] = max(replay, key=lambda row: row['wall_seconds']) if replay else None
            results[name] = summary
        for name in results:
            results[name]['measured_window_vs_fixed8'] = recipe.study.score(audio['fixed8'], audio[name], 48000)
    write_json(args.output/'summary.json', {
        'status': 'untimed_validation' if args.untimed else 'measured',
        'host_sha256': sha256(host), 'recipe_sha256': sha256(Path(__file__)),
        'host_source_sha256': sha256(CAMPAIGN.parent/'adaptive-ceiling-swarm/agents/081/test.cpp'),
        'rate': 48000, 'block': 128, 'controls': controls,
        'warmup': '3 complete clips +64 callbacks; same continuous cyclic schedule as081',
        'timing_scope': 'individual DSP Lab measure_batch calls, instrumentation included; output copies/counters outside clock',
        'quality_scope': 'all measured-window outputs, no fitting; warmup outputs not captured; cold complete records retained separately',
        'limits': ['One serial run per library, not paired comparative speed evidence.',
                   'Observed macOS callback distribution only; no MPC deadline guarantee.',
                   'Counters omit concurrent fade paths; replay counts alone are not complete work accounting.',
                   'Fixed1 is a cost reference and is not required to preserve fixed8 output.',
                   'Raw callback vectors local and hashed; disposable output audio removed.'],
        'cases': results})
    print({name: row.get('wall_seconds', {}) for name, row in results.items()})


if __name__ == '__main__':
    main()
