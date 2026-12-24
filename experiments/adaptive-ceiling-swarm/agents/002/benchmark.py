"""Thin Fatstack recipe: current Auto-on versus identical-workload fixed factors.
No timings run without --quiet-window-confirmed; --plan writes metadata only.
"""
import argparse
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from dsp_lab import signals
from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'experiments/adaptive-oversampling'))
import run_study as study


def workload(name, rate):
    seconds = 4.2 if name == 'silence_wake' else 1.5
    # Deliberately retain a partial final callback for common block sizes.
    n = round(seconds * rate) + 13
    t = signals.time_axis(rate, n)
    controls = [65, 60, 0]
    if name == 'quiet_bass':
        v = signals.tone(t, 113.731, .07)
        x = signals.stereo(v, -.443 * v)
        controls = [30, 20, -6]
    elif name == 'busy_transients':
        v = signals.normal_noise(.20, n, seed=44002)
        v += signals.tone(t, 9973, .25) + signals.tone(t, 91, .45)
        v *= np.exp(-np.remainder(t, .173) / .025)
        x = signals.stereo(v, -.37 * v)
    elif name == 'quiet_to_hot':
        v = signals.normal_noise(.015, n, seed=rate + 274) + signals.tone(t, 127.371, .04)
        v[(t > .531) & (t < 1.137)] *= 17.3
        x = signals.stereo(v, v * .417)
    else:
        v = signals.tone(t, 373.173, .07)
        v[(t > .6) & (t < 3.5)] = 0
        x = signals.stereo(v, -v * .31)
        controls = [55, 35, 0]
    x[t < .031] = 0
    x[t > seconds - .12] = 0
    return x.astype('<f4'), controls


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--capture', type=Path, default=Path('/private/tmp/fatstack-stable-island-final'))
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--blocks', type=int, nargs='+', default=[128, 511])
    p.add_argument('--rate', type=int, default=48000)
    p.add_argument('--pairs', type=int, default=4)
    p.add_argument('--loops', type=int, default=1)
    p.add_argument('--plan', action='store_true')
    p.add_argument('--quiet-window-confirmed', action='store_true')
    a = p.parse_args()
    if min(a.pairs, a.loops, a.rate, *a.blocks) <= 0:
        p.error('counts must be positive')
    a.output.mkdir(parents=True, exist_ok=True)
    dist = importlib.metadata.distribution('freqheads-dsp-lab')
    metadata = {
        'status': 'pending_quiet_window', 'platform': platform.platform(),
        'python': sys.version, 'dsp_lab_direct_url': json.loads(dist.read_text('direct_url.json')),
        'topology': 'current limiter-only oversampling; compressor/filter/control clocks at host rate',
        'candidate': 'auto.dylib Auto-on requested through policy 8x; present certificate is 2x/8x, not adaptive ceilings',
        'references': ['island.dylib fixed1x', 'island.dylib fixed2x', 'island.dylib fixed4x', 'island.dylib fixed8x'],
        'released_comparison': 'none; released full-core graph intentionally excluded from same-topology ratios',
        'rate': a.rate, 'blocks': a.blocks, 'pairs': a.pairs, 'loops': a.loops,
        'warmup': 'fresh process/instance per member; 3 complete clips plus DSP Lab 64 callback warmup; continuous state during measured loops',
        'cost_scope': 'entire native process callback including detector/history/replay/transitions; setup excluded; no overhead subtraction',
        'limits': ['batch distribution only; native host does not expose individual callback p95/p99/max',
                   'cold startup excluded from timing; render correctness/quality is separate',
                   'native macOS only; no actual MPC, listening or quality-improvement claim',
                   'no CPU percentage or audibility acceptance threshold approved'],
        'binaries': {name: sha256(a.capture/name) for name in ('host', 'auto.dylib', 'island.dylib')},
        'adapter_sha256': sha256(Path(__file__)),
    }
    write_json(a.output/'PLAN.json', metadata)
    if a.plan:
        write_json(a.output/'result.json', {**metadata, 'cases': [], 'timings_run': False})
        return
    if not a.quiet_window_confirmed:
        p.error('timings require coordinator-scheduled quiet window and --quiet-window-confirmed')
    rows = []
    for name in ('quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake'):
        x, controls = workload(name, a.rate)
        for block in a.blocks:
            callbacks = math.ceil(len(x)/block)
            for factor in ('1x', '2x', '4x', '8x'):
                pairs = []
                for order in paired_order(a.pairs):
                    pair = {'order': list(order), 'load_average_before': list(os.getloadavg())}
                    for label in order:
                        args = SimpleNamespace(output=a.capture, plugin=a.capture/('island.dylib' if label == 'reference' else 'auto.dylib'))
                        policy = factor if label == 'reference' else '8x'
                        command = study.command(args, 'benchmark', a.rate, block, controls, policy, False, len(x), callbacks*a.loops)
                        run = subprocess.run(command, input=x.tobytes(), capture_output=True, check=True)
                        pair[label] = json.loads(run.stdout)
                        pair[label+'_command'] = command
                        pair[label+'_stderr'] = run.stderr.decode()
                    pair['load_average_after'] = list(os.getloadavg())
                    pairs.append(pair)
                summary = summarize_pairs(pairs)
                rows.append({'workload': name, 'controls': controls, 'rate': a.rate, 'block': block,
                             'frames': len(x), 'partial_callback_frames': len(x)%block,
                             'input_sha256': __import__('hashlib').sha256(x.tobytes()).hexdigest(),
                             'baseline': factor, 'timing': summary,
                             'auto_cpu_over_fixed_per_pair': [r['candidate']['cpu_seconds']/r['reference']['cpu_seconds'] if r['reference']['cpu_seconds'] else None for r in pairs]})
                write_json(a.output/'result.json', {**metadata, 'status': 'running', 'timings_run': True, 'cases': rows})
    write_json(a.output/'result.json', {**metadata, 'status': 'complete', 'timings_run': True, 'cases': rows})


if __name__ == '__main__':
    main()
