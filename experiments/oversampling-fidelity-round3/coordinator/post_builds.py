"""Build corrected research consumers against installed headers and ARM targets."""
from pathlib import Path
import importlib.util
import json
import os
import subprocess
from types import SimpleNamespace
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('/private/tmp/fatstack-r3-post-builds')
REPORT = HERE / 'results/post-builds.json'
if OUT.exists() or REPORT.exists():
    raise SystemExit('Fresh build outputs required')
OUT.mkdir()
result = {'status': 'running', 'commands': [], 'native_wheel_cases': [], 'target_artifacts': {}, 'limits': [
    'ARM links use the actual SDK compiler-default contraction policy, distinct from native study contraction-off.',
    'No target execution, numerical parity, CPU, deadline, installation or listening claim.',
    'Only adaptive ARM variants are linked; target default/fixed variants are not covered.',
    'Reuses086 vendor objects and compiler caches; original source libraries and receipts remain unchanged.',
]}
env = os.environ.copy()
env.update(ZIG_GLOBAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-global', ZIG_LOCAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-local')


def run(command):
    proc = subprocess.run(command, capture_output=True, text=True, env=env)
    record = {'command': command, 'exit': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr}
    result['commands'].append(record)
    write_json(REPORT, result)
    if proc.returncode:
        raise RuntimeError(str(record))
    return record


try:
    build = json.loads((HERE / 'results/post-gain.json').read_text())
    package = json.loads((HERE / 'results/coherent-contiguous-package.json').read_text())
    include = package['packages']['coherent']['installed_include']
    spec = importlib.util.spec_from_file_location('post_build_fixture', ROOT / 'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
    recipe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recipe)
    for name, record in build['candidates'].items():
        stage = Path(record['stage'])
        command, = [c for c in build['commands'] if '-dynamiclib' in c and '-DFATSTACK_ISLAND_AUTO=1' in c and str(stage / 'src/Fatstack.cpp') in c]
        command = [v for v in command if not(v.startswith('-I') and '/dsp-lab/' in v)]
        command.insert(1, '-I' + include)
        dest = OUT / (name + '-wheel-adaptive.dylib')
        command[command.index('-o') + 1] = str(dest)
        run(command)
        for workload in ['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake']:
            x, controls = recipe.workload(workload, 48000)
            for block in [37, 511]:
                for factor in ['1x', '2x', '4x', '8x']:
                    def render(binary):
                        return recipe.study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=binary), x, 48000, block, controls, factor, True)[0]
                    metric = recipe.study.score(render(stage / 'adaptive.dylib'), render(dest), 48000)
                    result['native_wheel_cases'].append({'candidate': name, 'workload': workload, 'block': block, 'factor': factor, 'metrics': metric})
                    assert metric['unequal_float_words'] == 0
    target = json.loads((HERE.parent / 'agents/086/result.json').read_text())
    mappings = [('balanced', 'balanced', 'post_balanced', 'post-balanced'), ('balanced_contiguous', 'balanced-contiguous', 'post_contiguous', 'post-contiguous')]
    for old_label, old_stage, new_label, new_stage in mappings:
        for arch in ['arm32', 'arm64']:
            for step in ['compile', 'link', 'file']:
                label = old_label + '-' + arch + '-sdk-default-' + step
                entry, = [r for r in target['commands'] if r['label'] == label and r['returncode'] == 0]
                command = [v.replace('/private/tmp/fatstack-r3-' + old_stage + '/', '/private/tmp/fatstack-r3-' + new_stage + '/').replace('/private/tmp/fatstack-r3-086/' + old_label + '-', str(OUT / (new_label + '-'))) for v in entry['command']]
                run(command)
            path = OUT / (new_label + '-' + arch + '-sdk-default.so')
            result['target_artifacts'][str(path)] = sha256(path)
    result['source_hashes'] = {str(Path(c['stage']) / 'src/LimiterIsland.h'): sha256(Path(c['stage']) / 'src/LimiterIsland.h') for c in build['candidates'].values()}
    result['native_artifacts'] = {str(p): sha256(p) for p in OUT.glob('*.dylib')}
    result['status'] = 'complete'
    result['recipe_sha256'] = sha256(Path(__file__))
    print('Installed-header exact records:', len(result['native_wheel_cases']), '; strict target links:', len(result['target_artifacts']))
except Exception as exc:
    result['status'] = 'failed'
    result['error'] = str(exc)
    raise
finally:
    write_json(REPORT, result)
