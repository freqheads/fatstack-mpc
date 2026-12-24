"""Fatstack campaign recipe: whole-callback CPU and matching-input fidelity.

Reuse DSP Lab timing/provenance and the retained Fatstack native ABI adapter.
Builds and quality renders must finish before the serial timing phase starts.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
from types import SimpleNamespace

from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    'fatstack_direct_baselines', ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)
study = recipe.study
ACTIVE_OUTPUT = None
ACTIVE_STAGE = None


def main():
    global ACTIVE_OUTPUT, ACTIVE_STAGE
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--candidate', action='append', required=True,
                        help='unique-name=/absolute/candidate.dylib; ceiling8 only')
    parser.add_argument('--capture', type=Path, default=Path('/private/tmp/fatstack-stable-island-final'))
    parser.add_argument('--reference', type=Path, default=Path('/private/tmp/fatstack-swarm-005/128.dylib'))
    parser.add_argument('--reference64', type=Path, default=Path('/private/tmp/fatstack-swarm-005/64.dylib'))
    parser.add_argument('--released', type=Path, default=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--blocks', nargs='+', type=int, default=[128, 511])
    parser.add_argument('--pairs', type=int, default=4)
    parser.add_argument('--quality-only', action='store_true')
    parser.add_argument('--quiet-window-confirmed', action='store_true')
    args = parser.parse_args()
    if min(args.pairs, *args.blocks) <= 0:
        parser.error('positive pairs/blocks required')
    candidates = {}
    for value in args.candidate:
        name, path = value.split('=', 1)
        if name in candidates or not name:
            parser.error('candidate names must be unique and nonempty')
        candidates[name] = Path(path).resolve(strict=True)
    if not args.quality_only and not args.quiet_window_confirmed:
        parser.error('serial timings require --quiet-window-confirmed')
    if any((args.output/name).exists() for name in ('PLAN.json', 'quality.json', 'cpu.json', 'FAILURE.json')):
        parser.error('use a fresh output directory; prior records will not be overwritten')
    args.output.mkdir(parents=True, exist_ok=True)
    ACTIVE_OUTPUT = args.output
    ACTIVE_STAGE = 'provenance'
    metadata = {
        'platform': platform.platform(), 'rate': 48000,
        'candidate_scope': 'ceiling8 private limiter-only prototypes; not integrated product',
        'cpu_scope': 'entire callback including detector/history/transitions; setup excluded; no subtraction',
        'other_controls': {'auto_gain': False, 'mix': 1.0, 'output_trim_db': 0.0},
        'quality_scope': 'complete stereo record, zero offset, no fitting or sample exclusion',
        'engineering_screen': 'existing Fatstack -70 RMS/-45 peak/-55 10ms/SNR60 gates; not hearing thresholds',
        'reference_limit': '128x same topology, finite shared FIR; reference convergence is cohort-dependent',
        'timing_limit': 'macOS batch process-CPU pairs, no machine-wide exclusivity or MPC/listening claim',
        'binaries': {name: {'path': str(path), 'sha256': sha256(path)} for name, path in
                     {**candidates, 'host': args.capture/'host',
                      'fixed': args.capture/'island.dylib', 'reference128': args.reference,
                      'reference64': args.reference64,
                      'released1x': args.released}.items()},
        'dsp_lab_pin': (ROOT/'requirements-dsp-lab.txt').read_text().strip(),
        'recipe_sha256': sha256(Path(__file__)),
        'fixture_recipe_sha256': sha256(Path(recipe.__file__)),
    }
    write_json(args.output/'PLAN.json', metadata)
    quality, timings = [], []
    ACTIVE_STAGE = 'quality'
    write_json(args.output/'quality.json', {**metadata, 'status': 'running', 'cases': quality})
    for workload in ('quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake'):
        x, controls = recipe.workload(workload, 48000)
        for block in args.blocks:
            context = {'workload': workload, 'controls': controls, 'block': block,
                       'frames': len(x), 'input_sha256': hashlib.sha256(x.tobytes()).hexdigest()}
            rendered = {}
            for factor in ('1x', '2x', '4x', '8x'):
                rendered[factor], _ = study.render(SimpleNamespace(output=args.capture,
                    plugin=args.capture/'island.dylib'), x, 48000, block, controls, factor)
            high, _ = study.render(SimpleNamespace(output=args.capture, plugin=args.reference),
                                   x, 48000, block, controls, '8x')
            middle, _ = study.render(SimpleNamespace(output=args.capture, plugin=args.reference64),
                                     x, 48000, block, controls, '8x')
            convergence = study.score(high, middle, 48000)
            fixed_scores = {factor: study.score(high, y, 48000) for factor, y in rendered.items()}
            for name, binary in candidates.items():
                y, trace = study.render(SimpleNamespace(output=args.capture, plugin=binary),
                                       x, 48000, block, controls, '8x')
                quality.append({**context, 'candidate': name, 'trace': trace,
                    'reference_convergence64_to128': convergence,
                    'versus_fixed8': study.score(rendered['8x'], y, 48000),
                    'versus_reference128': study.score(high, y, 48000),
                    'fixed_versus_reference128': fixed_scores})
                write_json(args.output/'quality.json', {**metadata, 'status': 'running', 'cases': quality})
    write_json(args.output/'quality.json', {**metadata, 'status': 'complete', 'cases': quality})
    if args.quality_only:
        return
    # All correctness work above is complete; CPU pairs run serially below.
    ACTIVE_STAGE = 'cpu'
    write_json(args.output/'cpu.json', {**metadata, 'cases': timings, 'status': 'running'})
    for workload in ('quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake'):
        x, controls = recipe.workload(workload, 48000)
        for block in args.blocks:
            for name, binary in candidates.items():
                for factor in ('1x', '2x', '4x', '8x', 'released1x'):
                    pairs = []
                    for order in paired_order(args.pairs):
                        pair = {'order': list(order), 'load_average_before': list(os.getloadavg())}
                        for label in order:
                            baseline = args.released if factor == 'released1x' else args.capture/'island.dylib'
                            plugin = baseline if label == 'reference' else binary
                            command = study.command(SimpleNamespace(output=args.capture, plugin=plugin),
                                'benchmark', 48000, block, controls,
                                ('1x' if factor == 'released1x' else factor) if label == 'reference' else '8x', False,
                                len(x), math.ceil(len(x)/block))
                            run = subprocess.run(command, input=x.tobytes(), capture_output=True, check=True)
                            pair[label] = json.loads(run.stdout)
                            pair[label+'_command'] = command
                            pair[label+'_stderr'] = run.stderr.decode()
                        pair['load_average_after'] = list(os.getloadavg())
                        pairs.append(pair)
                    timings.append({'workload': workload, 'controls': controls, 'block': block,
                        'candidate': name, 'baseline': factor,
                        'input_sha256': hashlib.sha256(x.tobytes()).hexdigest(),
                        'timing': summarize_pairs(pairs),
                        'cpu_ratios': [p['candidate']['cpu_seconds']/p['reference']['cpu_seconds'] for p in pairs]})
                    write_json(args.output/'cpu.json', {**metadata, 'cases': timings, 'status': 'running'})
    write_json(args.output/'cpu.json', {**metadata, 'cases': timings, 'status': 'complete'})


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        if ACTIVE_OUTPUT is not None:
            write_json(ACTIVE_OUTPUT/'FAILURE.json', {
                'status': 'failed', 'stage': ACTIVE_STAGE,
                'exception_type': type(error).__name__, 'message': str(error),
                'command': sys.argv,
                'stderr': (error.stderr.decode(errors='replace') if isinstance(getattr(error, 'stderr', None), bytes)
                           else getattr(error, 'stderr', None)),
                'partial_records': 'quality.json/cpu.json status running is incomplete, never a pass'})
        raise
