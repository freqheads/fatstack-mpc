"""Correct the experimental FIR route's fixed post gain after worker087 traces."""
from pathlib import Path
import difflib
import importlib.util
import json
import shutil
import subprocess
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORT = HERE / 'results/post-gain.json'
if REPORT.exists():
    raise SystemExit('Fresh report required')
specs = {
    'post_balanced': ('balanced', 'balanced.json', 'post-balanced'),
    'post_contiguous': ('balanced-contiguous', 'balanced-contiguous.json', 'post-contiguous'),
}
write_json(HERE / 'post-gain-plan.json', {
    'trigger': '087 preserves the exact079 outputs and reconstructs their block differences from delayed native post-gain activity flags. FIR pre-ring is nonzero when the native path was silent.',
    'change': 'Apply fixed -0.1dB to every real FIR output. Preserve native1x and certified-native route flags, all controls, gain timeline, kernels, latency and production/default branches.',
    'gates': 'Actual SDK/048policy; all original workloads/factors37/511; exact1x and default preservation; frozen079 five signed/burst inputs at44.1/48k and37/128, all factors, fixed+adaptive. Keep any residual failures, do not equate argmax with latency.',
    'limits': 'New named derivatives only; original six remain immutable controls. This does not fix inherited upstream44.1k startup, full-chain reference convergence or establish audibility/CPU/hardware acceptance.',
    'causal_report_sha256': sha256(HERE.parent / 'agents/087/result.json'),
})
result = {'status': 'running', 'candidates': {}, 'commands': [], 'limits': [
    'Only real FIR post-gain policy changes; no production, UI, schema or dependency-pin edit.',
    'Study contraction-off arithmetic; other compiler policies and target runtime remain separate.',
    '44.1k upstream startup/partition and fullband filter limitations remain.',
    'No CPU, MPC execution or listening conclusion.',
]}


def run(command):
    result['commands'].append(command)
    proc = subprocess.run(command, capture_output=True, text=True)
    receipt = {'command': command, 'exit': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr}
    if proc.returncode:
        result['failed_command'] = receipt
        raise RuntimeError(str(receipt))
    return receipt


try:
    spec = importlib.util.spec_from_file_location('post_gain_fixture', ROOT / 'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
    recipe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recipe)
    inputs_path = Path('/private/tmp/fatstack-r3-079/inputs.npz')
    inputs = np.load(inputs_path)
    for name, (parent_name, parent_report, new_name) in specs.items():
        parent = Path('/private/tmp/fatstack-r3-' + parent_name)
        out = Path('/private/tmp/fatstack-r3-' + new_name)
        if out.exists():
            raise RuntimeError('Fresh source required: ' + str(out))
        shutil.copytree(parent / 'src', out / 'src')
        shutil.copytree(parent / 'dsp-lab', out / 'dsp-lab', ignore=shutil.ignore_patterns('build', 'dist', '*.egg-info', '__pycache__'))
        header = out / 'src/LimiterIsland.h'
        old = header.read_text()
        needle = 'const double y=delayed.post?fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f)):x;'
        assert old.count(needle) == 1
        corrected = old.replace(needle, 'const double y=fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f));')
        header.write_text(corrected)
        (HERE / (new_name + '.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True), corrected.splitlines(True), fromfile='a/' + parent_name + '/LimiterIsland.h', tofile='b/' + new_name + '/LimiterIsland.h')))
        entry = result['candidates'][name] = {'parent': str(parent), 'stage': str(out), 'tests': [], 'preservation': [], 'transients': [], 'prefix': []}
        libraries = {}
        for command in json.loads((HERE / 'results' / parent_report).read_text())['commands']:
            if '-dynamiclib' not in command and not any(v.endswith('/sdk-test.cpp') or v.endswith('/policy.cpp') for v in command):
                continue
            cmd = [v.replace(str(parent), str(out)) for v in command]
            for value in command:
                path = Path(value)
                if value.startswith(str(parent) + '/') and path.suffix == '.cpp' and path.parent == parent:
                    (out / path.name).write_text(path.read_text().replace(str(parent), str(out)))
            run(cmd)
            dest = Path(cmd[cmd.index('-o') + 1])
            if '-dynamiclib' in cmd:
                libraries[dest.stem] = dest
            else:
                entry['tests'].append(run([str(dest)]))

        def render(path, x, controls, rate=48000, block=128, factor='8x', events=False):
            return recipe.study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=path), x, rate, block, controls, factor, events)[0]

        for workload in ['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake']:
            x, controls = recipe.workload(workload, 48000)
            for block in [37, 511]:
                for factor in ['1x', '2x', '4x', '8x']:
                    y = render(libraries['adaptive'], x, controls, block=block, factor=factor, events=True)
                    previous = render(parent / 'adaptive.dylib', x, controls, block=block, factor=factor, events=True)
                    fixed = render(libraries['fixed'], x, controls, block=block, factor=factor, events=True)
                    score = recipe.study.score(previous, y, 48000)
                    entry['preservation'].append({'workload': workload, 'block': block, 'factor': factor, 'parent': score, 'own_fixed': recipe.study.score(fixed, y, 48000)})
                    if factor == '1x':
                        assert score['unequal_float_words'] == 0
                    d = recipe.study.score(render(parent / 'default.dylib', x, controls, block=block, factor=factor), render(libraries['default'], x, controls, block=block, factor=factor), 48000)
                    assert d['unequal_float_words'] == 0
        for rate in [44100, 48000]:
            for fixture in inputs.files:
                x = inputs[fixture]
                for mode in ['fixed', 'adaptive']:
                    for factor in ['1x', '2x', '4x', '8x']:
                        a = render(libraries[mode], x, [0, 0, -6], rate, 37, factor)
                        b = render(libraries[mode], x, [0, 0, -6], rate, 128, factor)
                        entry['transients'].append({'rate': rate, 'fixture': fixture, 'mode': mode, 'factor': factor, 'partition37_vs128': recipe.study.score(a, b, rate), 'finite': bool(np.isfinite(a).all() and np.isfinite(b).all()), 'tail_peak': float(max(abs(a[-4096:]).max(), abs(b[-4096:]).max()))})
        for block in [37, 128, 511]:
            for onset in [11999, 12000, 12001, 12079, 12080, 12511, 12512, 12513] + [(15000 // block) * block + i for i in [1, 31, 63]]:
                t = np.arange(22013) / 48000
                v = .07 * np.sin(2 * np.pi * 21001 * t)
                x = np.column_stack([v, -.413 * v]).astype('<f4')
                hot = x.copy();hot[onset:onset + 128] *= 40
                a = render(libraries['adaptive'], x, [30, 20, -6], block=block)
                b = render(libraries['adaptive'], hot, [30, 20, -6], block=block)
                peak = float(abs(a[:onset - 32] - b[:onset - 32]).max())
                entry['prefix'].append({'block': block, 'onset': onset, 'pre_onset_minus32_peak': peak})
                assert peak == 0
        entry['libraries'] = {n: str(p) for n, p in libraries.items()}
        entry['hashes'] = {str(p): sha256(p) for p in [header, *libraries.values()]}
        entry['summary'] = {'preservation_cases': len(entry['preservation']), 'prefix_cases': len(entry['prefix']), 'transient_comparisons': len(entry['transients']), 'transient_partition_failures_by_rate': {str(rate): sum(not r['partition37_vs128']['screen_pass'] for r in entry['transients'] if r['rate'] == rate) for rate in [44100, 48000]}}
        write_json(REPORT, result)
        print(name, entry['summary'], flush=True)
    result['status'] = 'complete'
    result['fixture_sha256'] = sha256(inputs_path)
    result['recipe_sha256'] = sha256(Path(__file__))
except Exception as exc:
    result['status'] = 'failed'
    result['error'] = str(exc)
    raise
finally:
    write_json(REPORT, result)
