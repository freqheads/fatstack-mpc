"""Untimed full-record screens of frozen, plugin-specific CPU input proposals."""
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
import recipes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TMP = Path('/private/tmp/fatstack-r3-093')
spec = importlib.util.spec_from_file_location('study093', ROOT / 'experiments/adaptive-oversampling/run_study.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)
CANDIDATES = {n: Path('/private/tmp/fatstack-r3-' + p) for n, p in
              [('post_balanced', 'post-balanced'), ('post_contiguous', 'post-contiguous')]}

def digest(x): return hashlib.sha256(x.tobytes()).hexdigest()

def main():
    resume = '--resume-frozen-preflight' in sys.argv
    if (HERE / 'PLAN.json').exists() and not resume: raise RuntimeError('Frozen plan exists; preserve prior run')
    if resume and (TMP / 'raw.json').exists(): raise RuntimeError('Resume only before any outputs')
    inputs = {name: recipes.workload(name)[0] for name in recipes.NAMES}
    raw_inputs = TMP / 'inputs.npz'
    np.savez(raw_inputs, **inputs)
    build_report = ROOT / 'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json'
    builds = json.loads(build_report.read_text())
    dist = importlib.metadata.distribution('freqheads-dsp-lab')
    source_manifest = {}
    for n, path in CANDIDATES.items():
        source_manifest[n] = {str(p): sha256(p) for folder in ['src', 'dsp-lab/src']
                              for p in sorted((path / folder).rglob('*'))
                              if p.is_file() and p.suffix in ('.h', '.hpp', '.cpp', '.py')}
    plan = {'status': 'frozen_before_outputs', 'worker_id': '093', 'rate': recipes.RATE,
            'frames': recipes.FRAMES, 'workloads': list(recipes.NAMES), 'blocks': [128, 511],
            'ceilings': ['1x', '2x', '4x', '8x'], 'controls': recipes.CONTROLS,
            'events': False, 'timings_run': False,
            'recipe_sha256': sha256(HERE / 'recipes.py'), 'runner_sha256': sha256(Path(__file__)),
            'study_source_sha256': sha256(Path(study.__file__)),
            'host': {'path': '/private/tmp/fatstack-stable-island-final/host',
                     'sha256': sha256(Path('/private/tmp/fatstack-stable-island-final/host'))},
            'input_archive': {'path': str(raw_inputs), 'sha256': sha256(raw_inputs)},
            'inputs': {n: {'sha256': digest(x), 'shape': list(x.shape), 'dtype': str(x.dtype),
                           'peak': float(abs(x).max()), 'channel_unequal_words': int(np.count_nonzero(x[:, 0] != x[:, 1]))} for n, x in inputs.items()},
            'sources': source_manifest,
            'binaries': {n: {m: {'path': str(path / (m + '.dylib')), 'sha256': sha256(path / (m + '.dylib'))}
                            for m in ['adaptive', 'fixed']} for n, path in CANDIDATES.items()},
            'build_commands': builds['commands'], 'build_record_sha256': sha256(build_report),
            'shared_dependency': {'version': dist.version, 'direct_url': json.loads(dist.read_text('direct_url.json'))},
            'boundaries': {'validation': 'Fresh instance per full cold record. Full startup, all transitions, final 8192 zero frames and partial final callback retained. No timing, fitting, alignment, trimming or gain normalization.',
                           'proposed_timing': 'Coordinator only. Identical bytes, controls, block, policy and repetition/setup schedule within every pair. Setup/loading excluded; entire callback includes detection, histories, replay, fades, output. Warm state and wrap seam must be declared and separately validated; this run only certifies cold records.',
                           'factor_baselines': 'Actual released1x plus each same-kernel fixed1/2/4/8; fixed controls and inputs identical. Fixed ceiling preservation is distinct from quality over1x.'}}
    if resume:
        frozen = json.loads((HERE / 'PLAN.json').read_text())
        for key in ('inputs', 'sources', 'binaries', 'recipe_sha256', 'host', 'build_commands', 'blocks', 'ceilings', 'controls'):
            assert frozen[key] == plan[key], key
        plan = frozen
    else:
        write_json(HERE / 'PLAN.json', plan)
    rows = []
    for name, x in inputs.items():
        for block in plan['blocks']:
            for ceiling in plan['ceilings']:
                for candidate, path in CANDIDATES.items():
                    outputs = {}; traces = {}; commands = {}
                    for mode in ['fixed', 'adaptive']:
                        args = SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=path / (mode + '.dylib'))
                        commands[mode] = study.command(args, 'render', recipes.RATE, block, recipes.CONTROLS, ceiling, False, len(x))
                        outputs[mode], traces[mode] = study.render(args, x, recipes.RATE, block, recipes.CONTROLS, ceiling)
                    metrics = study.score(outputs['fixed'], outputs['adaptive'], recipes.RATE)
                    rows.append({'candidate': candidate, 'workload': name, 'block': block, 'ceiling': ceiling,
                                 'input_sha256': digest(x), 'commands': commands, 'metrics': metrics,
                                 'finite': all(bool(np.isfinite(y).all()) for y in outputs.values()),
                                 'output_sha256': {m: digest(y) for m, y in outputs.items()}, 'traces': traces})
                    write_json(TMP / 'raw.json', rows)
        print(name, 'complete', flush=True)
    failed = [r for r in rows if not r['finite'] or not r['metrics']['screen_pass']]
    report = {'worker_id': '093', 'question': 'Freeze sustained quiet/hot and alternating-duty CPU cohorts with identical input/setup boundaries.',
              'kind': 'frozen_recipes_and_untimed_validation', 'status': 'complete_with_screen_failures' if failed else 'complete',
              'method': plan['boundaries'], 'timings_run': False,
              'plan_sha256': sha256(HERE / 'PLAN.json'), 'commands': [sys.executable, str(Path(__file__)), *sys.argv[1:]],
              'execution_note': 'Initial invocation was terminated by 1-second command timeout after preflight, before any raw output. Explicit resume verifies all frozen inputs/sources/binaries/controls/blocks/ceilings. Initial runner retained.',
              'executed_runner_sha256': sha256(Path(__file__)),
              'raw_record': {'path': str(TMP / 'raw.json'), 'sha256': sha256(TMP / 'raw.json')},
              'scalar_metrics': {'comparisons': len(rows), 'screen_passes': len(rows) - len(failed), 'failures': len(failed),
                                 'max_residual_rms_dbfs': max(r['metrics']['residual_rms_dbfs'] for r in rows),
                                 'max_residual_peak_dbfs': max(r['metrics']['residual_peak_dbfs'] for r in rows)},
              'failures': failed, 'conclusion': 'Recipes are frozen for coordinator consideration. Same-ceiling preservation screens do not establish quality over1x or speed.',
              'limitations': ['48k cold full-record engineering screen only; no audibility or independent reference fidelity claim.',
                              'No physical replay counters: named hot input duty is not a certified executed-factor duty.',
                              'Warm timing schedule requires separate validation; no CPU, hardware or deadline claims.'],
              'runnable_artifact': str(HERE / 'recipes.py')}
    write_json(HERE / 'result.json', report)

if __name__ == '__main__': main()
