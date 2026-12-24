"""Fatstack second-round CPU matrix using shared timing and retained ABI recipes."""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import subprocess
from types import SimpleNamespace

from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('fatstack002', ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)
study = recipe.study

def fatstack_workload(name, rate):
    x, controls = recipe.workload('busy_transients' if name == 'mono_hot' else name, rate)
    if name == 'mono_hot':
        x[:, 1] = x[:, 0]
    return x, controls


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--candidate', action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workloads', nargs='+', choices=['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake', 'mono_hot'],
                        default=['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake'])
    parser.add_argument('--blocks', type=int, nargs='+', default=[128, 511])
    parser.add_argument('--ceilings', nargs='+', choices=['1x', '2x', '4x', '8x'], default=['8x'])
    parser.add_argument('--baselines', nargs='+', choices=['released1x', '1x', '2x', '4x', '8x'],
                        default=['released1x', '1x', '2x', '4x', '8x'])
    parser.add_argument('--pairs', type=int, default=4)
    parser.add_argument('--phase', choices=['interim', 'final'], default='final')
    parser.add_argument('--quiet-window-confirmed', action='store_true')
    parser.add_argument('--quality-only', action='store_true')
    args = parser.parse_args()
    if min(args.pairs, *args.blocks) < 1:
        parser.error('positive pair/block counts required')
    if not args.quality_only and not args.quiet_window_confirmed:
        parser.error('CPU timing requires a coordinator-confirmed quiet window')
    if args.output.exists():
        parser.error('output must be a new directory; old records are preserved')
    candidates = {}
    for item in args.candidate:
        name, value = item.split('=', 1)
        if not name or name in candidates:
            parser.error('unique nonempty candidate labels required')
        candidates[name] = Path(value).resolve(strict=True)
    current = Path('/private/tmp/fatstack-stable-island-final')
    released = Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
    args.output.mkdir(parents=True)
    metadata = {
        'phase': args.phase, 'platform': platform.platform(), 'rate': 48000,
        'timing_requested': not args.quality_only,
        'additional_profile': 'mono_hot copies busy_transients left into right; original four inputs remain unchanged',
        'controls': 'workload recipe; AutoGainoff/Mix100percent/Output0dB',
        'cost_scope': 'whole callback process CPU including detector/history/replay/transitions/dispatch; setup excluded; no subtraction',
        'warmup': '3 complete cyclic clips +64 callbacks then one complete callback-cycle of continuous state',
        'preservation_scope': 'all original cold stereo output, no fitting/normalization/trimming; same-topology fixed ceiling',
        'preservation_gates': 'retained Fatstack engineering screens, not hearing thresholds',
        'limits': ['Native Mac only, not MPC CPU/deadline or listening evidence.',
                   'Interim tournament is exploratory; final promotion requires retained full matrix and reference/stress qualification.',
                   'No machine-wide exclusivity established; campaign workers held at safe checkpoint.',
                   'Displayed/selected counters are not complete executed-path telemetry.'],
        'source_commit': '047ce3869da08f6ff536486acb15ace0867f4a29',
        'recipe_sha256': sha256(Path(__file__)), 'fixture_recipe_sha256': sha256(Path(recipe.__file__)),
        'dsp_lab_pin': (ROOT/'requirements-dsp-lab.txt').read_text().strip(),
        'binaries': {n: {'path': str(p), 'sha256': sha256(p)} for n, p in
                     {**candidates, 'host': current/'host', 'fixed': current/'island.dylib', 'released': released}.items()},
    }
    write_json(args.output/'PLAN.json', metadata)
    quality, times = [], []
    stage = 'quality'
    try:
        write_json(args.output/'quality.json', {**metadata, 'status': 'running', 'cases': quality})
        for workload in args.workloads:
            x, controls = fatstack_workload(workload, 48000)
            for block in args.blocks:
                for ceiling in args.ceilings:
                    ref, _ = study.render(SimpleNamespace(output=current, plugin=current/'island.dylib'),
                                          x, 48000, block, controls, ceiling)
                    for name, binary in candidates.items():
                        y, trace = study.render(SimpleNamespace(output=current, plugin=binary),
                                               x, 48000, block, controls, ceiling)
                        quality.append({'candidate': name, 'workload': workload, 'block': block,
                            'ceiling': ceiling, 'input_sha256': hashlib.sha256(x.tobytes()).hexdigest(),
                            'metrics': study.score(ref, y, 48000), 'trace': trace})
                        write_json(args.output/'quality.json', {**metadata, 'status': 'running', 'cases': quality})
        write_json(args.output/'quality.json', {**metadata, 'status': 'complete', 'cases': quality})
        if args.quality_only:
            return
        stage = 'cpu'
        write_json(args.output/'cpu.json', {**metadata, 'status': 'running', 'cases': times})
        for workload in args.workloads:
            x, controls = fatstack_workload(workload, 48000)
            for block in args.blocks:
                for ceiling in args.ceilings:
                    for name, binary in candidates.items():
                        for baseline in args.baselines:
                            pairs = []
                            for order in paired_order(args.pairs):
                                pair = {'order': list(order), 'load_average_before': list(os.getloadavg())}
                                for label in order:
                                    plugin = (released if baseline == 'released1x' else current/'island.dylib') if label == 'reference' else binary
                                    policy = ('1x' if baseline == 'released1x' else baseline) if label == 'reference' else ceiling
                                    command = study.command(SimpleNamespace(output=current, plugin=plugin),
                                        'benchmark', 48000, block, controls, policy, False,
                                        len(x), math.ceil(len(x)/block))
                                    run = subprocess.run(command, input=x.tobytes(), capture_output=True, check=True)
                                    pair[label] = json.loads(run.stdout)
                                    pair[label+'_command'] = command
                                    pair[label+'_stderr'] = run.stderr.decode(errors='replace')
                                pair['load_average_after'] = list(os.getloadavg())
                                pairs.append(pair)
                            times.append({'candidate': name, 'workload': workload, 'block': block,
                                'controls': controls, 'ceiling': ceiling, 'baseline': baseline,
                                'input_sha256': hashlib.sha256(x.tobytes()).hexdigest(),
                                'timing': summarize_pairs(pairs),
                                'cpu_ratios': [p['candidate']['cpu_seconds']/p['reference']['cpu_seconds'] for p in pairs]})
                            write_json(args.output/'cpu.json', {**metadata, 'status': 'running', 'cases': times})
                            print(workload, name, ceiling, baseline, flush=True)
        write_json(args.output/'cpu.json', {**metadata, 'status': 'complete', 'cases': times})
    except Exception as exc:
        stderr = getattr(exc, 'stderr', None)
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors='replace')
        write_json(args.output/'FAILURE.json', {'status': 'failed', 'stage': stage,
            'exception_type': type(exc).__name__, 'message': str(exc), 'stderr': stderr,
            'quality_cases_complete': len(quality), 'cpu_comparisons_complete': len(times)})
        raise


if __name__ == '__main__':
    main()
