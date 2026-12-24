"""Fatstack adapter for the private contiguous sparse DSP Lab proposal."""
from pathlib import Path
import argparse
import importlib.util
import json
import shutil
import subprocess
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('/private/tmp/fatstack-r3-contiguous')
BASE = Path('/private/tmp/fatstack-r3-050')
REPORT = HERE / 'results/sparse-contiguous.json'
parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--use-existing-source', action='store_true')
args = parser.parse_args()
if REPORT.exists():
    raise SystemExit('Fresh report required')
if not args.use_existing_source:
    if OUT.exists():
        raise SystemExit('Fresh source required unless explicitly qualifying the prepared stage')
    shutil.copytree(BASE / 'src', OUT / 'src')
    shutil.copytree(BASE / 'dsp-lab', OUT / 'dsp-lab', ignore=shutil.ignore_patterns('build', 'dist', '*.egg-info', '__pycache__'))
    subprocess.run(['patch', '-p1', '-i', str(HERE / 'sparse-contiguous-dsp-lab.patch')], cwd=OUT / 'dsp-lab', check=True)
result = {'status': 'running', 'commands': [], 'tests': [], 'cases': [], 'limits': [
    'No CPU measurement until the final quiet window; no hardware or listening claims.',
    'Floating-point exception activity and alternate contraction contexts are not qualified.',
    'Mirrored histories and phase vectors increase allocated storage; this is not a memory optimization.',
    'Generic sanitizer build does not instrument the previously compiled CMSIS objects.',
    'Frozen parent050 and BALANCED stages remain unchanged.',
]}
sources = list((OUT / 'src').glob('*.h')) + list((OUT / 'src').glob('*.cpp')) + [
    OUT / 'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_sparse_event_decimator.hpp',
    OUT / 'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_bounded_sparse_composition.hpp',
    OUT / 'dsp-lab/tests/cpp/sparse_contiguous_test.cpp',
]
write_json(HERE / 'sparse-contiguous-plan.json', {
    'method': 'Separate050 derivative: contiguous phase-lane event scatter, mirrored ordered direct history, incremental invalid counts with full rescan on bound changes.',
    'reason': '050 still has variable modulo in event/tap loops and repeated eligibility scans. This changes actual execution, rather than adjusting thresholds or inferring CPU from MAC counts.',
    'qualification': 'Exact scalar/circular reference output and work counters, normal and sanitizer contracts, actual default/fixed/adaptive SDK builds, 96 complete stereo source-parent comparisons at37/511 with events and all factors.',
    'pre_wrapper_source_hashes': {str(p): sha256(p) for p in sources},
    'patch_sha256': sha256(HERE / 'sparse-contiguous-dsp-lab.patch'),
})


def execute(command):
    result['commands'].append(command)
    proc = subprocess.run(command, capture_output=True, text=True)
    receipt = {'command': command, 'exit': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr}
    if proc.returncode:
        result['failed_command'] = receipt
        raise RuntimeError(str(receipt))
    return receipt


try:
    parent = json.loads((HERE.parent / 'agents/050/result.json').read_text())
    contract = [v.replace(str(BASE), str(OUT)) for v in parent['commands'][-1]]
    contract = [v.replace(str(OUT / 'check.cpp'), str(OUT / 'dsp-lab/tests/cpp/sparse_contiguous_test.cpp')).replace(str(OUT / 'check'), str(OUT / 'contract')) for v in contract]
    execute(contract)
    result['tests'].append(execute([str(OUT / 'contract')]))
    sanitized = [v.replace(str(OUT / 'contract'), str(OUT / 'contract-sanitized')) for v in contract]
    sanitized[1:1] = ['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
    execute(sanitized)
    result['tests'].append(execute([str(OUT / 'contract-sanitized')]))
    libraries = {}
    for command in parent['commands']:
        if '-dynamiclib' not in command and not any(v.endswith('/sdk-test.cpp') for v in command):
            continue
        cmd = [v.replace(str(BASE), str(OUT)) for v in command]
        if any(v.endswith('/sdk-test.cpp') for v in cmd):
            (OUT / 'sdk-test.cpp').write_text((BASE / 'sdk-test.cpp').read_text().replace(str(BASE), str(OUT)))
        execute(cmd)
        dest = Path(cmd[cmd.index('-o') + 1])
        if '-dynamiclib' in cmd:
            libraries[dest.stem] = dest
        else:
            result['tests'].append(execute([str(dest)]))
    spec = importlib.util.spec_from_file_location('sparse_contiguous_fixture', ROOT / 'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
    recipe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recipe)
    for workload in ['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake']:
        x, controls = recipe.workload(workload, 48000)
        for block in [37, 511]:
            for factor in ['1x', '2x', '4x', '8x']:
                for mode, library in libraries.items():
                    def render(p):
                        return recipe.study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=p), x, 48000, block, controls, factor, True)
                    old, old_trace = render(BASE / library.name)
                    new, new_trace = render(library)
                    metric = recipe.study.score(old, new, 48000)
                    result['cases'].append({'workload': workload, 'block': block, 'factor': factor, 'mode': mode, 'metrics': metric, 'trace_equal': old_trace == new_trace})
                    assert metric['unequal_float_words'] == 0 and old_trace == new_trace
    result['status'] = 'complete'
    result['libraries'] = {n: str(p) for n, p in libraries.items()}
    result['hashes'] = {str(p): sha256(p) for p in [*sources, *libraries.values(), Path(__file__)]}
    print('Complete:', len(result['cases']), 'word-exact parent records; tests', len(result['tests']))
except Exception as exc:
    result['status'] = 'failed'
    result['error'] = str(exc)
    raise
finally:
    write_json(REPORT, result)
