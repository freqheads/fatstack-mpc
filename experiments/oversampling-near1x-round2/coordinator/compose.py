"""Private Fatstack composition: integrated ceilings/state + shared FIR/tanh proposals.

No CPU clocks. Generic implementations stay in their private DSP Lab stages.
"""
import difflib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
ROOT = CAMPAIGN.parents[1]
OUT = Path('/private/tmp/fatstack-r2-composed')
shared = OUT/'dsp-lab'
if not (shared/'src/dsp_lab/include/dsp_lab/runtime_tanh_lut.hpp').exists():
    shutil.copytree('/private/tmp/fatstack-r2-038/dsp-lab', shared, dirs_exist_ok=True)
    subprocess.run(['git', 'apply', str(HERE/'tanh-plateau-policy-dsp-lab.patch')], cwd=shared, check=True)
base = json.loads((CAMPAIGN/'agents/049/result.json').read_text())
f32 = json.loads(Path('/private/tmp/fatstack-r2-023/objects/build.json').read_text())
sys.path.insert(0, str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
spec = importlib.util.spec_from_file_location('recipe002', ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)
rows = []
for name, backend, curve in [
    ('neon-std', 'neon', 'std'),
    ('neon-lut', 'neon', 'lut'),
    ('neon-lut-plateau', 'neon', 'lut-plateau'),
    ('cmsis-std', 'cmsis', 'std'),
    ('cmsis-lut-plateau', 'cmsis', 'lut-plateau'),
]:
    dest = OUT/name
    shutil.copytree('/private/tmp/fatstack-r2-049/src', dest/'src', dirs_exist_ok=True)
    header = dest/'src/LimiterIsland.h'
    before = header.read_text()
    after = before
    inc = Path('/private/tmp/fatstack-r2-004/dsp-lab/src/dsp_lab/include')
    if backend == 'cmsis':
        inc = Path('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include')
        after = after.replace('#include <dsp_lab/runtime_fir_f32.hpp>',
                              '#include <dsp_lab/runtime_cmsis_fir_f32.hpp>')
        after = after.replace('using Kernel=dsp_lab::runtime::FirF32;',
                              'using Kernel=dsp_lab::runtime::CmsisFirF32;')
    if curve != 'std':
        saturated = 'true' if curve == 'lut-plateau' else 'false'
        after = after.replace('#include <array>',
            '#include <dsp_lab/runtime_tanh_lut.hpp>\n'
            f'inline const dsp_lab::runtime::CubicTanhLut<512,{saturated}> fatstackIslandTanhTable;\n'
            '#include <array>')
        after = after.replace('fatstackDynamics::softClip(x,knee)',
                              'dsp_lab::runtime::softClipWithTanh(x,knee,fatstackIslandTanhTable)')
    after = after.replace('Resume8x', 'Resume the selected nonlinear ceiling')
    header.write_text(after)
    (HERE/f'{name}.patch').write_text(''.join(difflib.unified_diff(
        before.splitlines(True), after.splitlines(True),
        fromfile='a/worker049/LimiterIsland.h', tofile=f'b/{name}/LimiterIsland.h')))

    def command(old):
        result = [v.replace('/private/tmp/fatstack-r2-049/', str(dest)+'/')
                  for v in old if not v.startswith('-I/private/tmp/fatstack-r2-049/dsp-lab/')]
        result[1:1] = ['-I'+str(inc), '-I'+str(shared/'src/dsp_lab/include')]
        if backend == 'cmsis':
            index = result.index('-o')
            result[index:index] = [obj['path'] for obj in f32['objects']]
        return result

    build = command(base['commands'][0])
    subprocess.run(build, check=True, capture_output=True)
    # Reuse the real SDK/chunk/automation/route-boundary test with this exact source.
    sdk_test = dest/'sdk-test.cpp'
    sdk_test.write_text((CAMPAIGN/'agents/049/test.cpp').read_text().replace(
        '/private/tmp/fatstack-r2-049/src', str(dest/'src')))
    sdk_build = command(base['commands'][1])
    sdk_build = [str(sdk_test) if v == str(CAMPAIGN/'agents/049/test.cpp') else v for v in sdk_build]
    # Original command records absolute paths; CAMPAIGN may be relative only in display.
    sdk_build = [str(sdk_test) if v.endswith('/agents/049/test.cpp') else v for v in sdk_build]
    subprocess.run(sdk_build, check=True, capture_output=True)
    sdk = subprocess.run([str(dest/'test')], check=True, capture_output=True, text=True)
    scores = []
    for workload in ('quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake'):
        x, controls = recipe.workload(workload, 48000)
        for policy in ('1x', '2x', '4x', '8x'):
            args = SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=dest/'auto.dylib')
            y, trace = study.render(args, x, 48000, 128, controls, policy)
            args.plugin = Path('/private/tmp/fatstack-stable-island-final/island.dylib')
            reference, _ = study.render(args, x, 48000, 128, controls, policy)
            scores.append({'workload': workload, 'factor': policy, 'block': 128,
                           'metrics': study.score(reference, y, 48000), 'trace': trace,
                           'input_sha256': __import__('hashlib').sha256(x.tobytes()).hexdigest()})
    rows.append({'name': name, 'backend': backend, 'curve': curve,
        'library': str(dest/'auto.dylib'), 'source_stage': str(dest/'src'),
        'build_command': build, 'sdk_build': sdk_build,
        'sdk_result': json.loads(sdk.stdout), 'sdk_stderr': sdk.stderr,
        'hashes': {'binary': sha256(dest/'auto.dylib'), 'header': sha256(header),
                   'sdk_test': sha256(sdk_test)}, 'cases': scores,
        'screen_passes': sum(s['metrics']['screen_pass'] for s in scores),
        'off_exact': all(s['metrics']['unequal_float_words'] == 0 for s in scores if s['factor'] == '1x')})
    write_json(HERE/'results/composed-quality.json', {
        'status': 'running', 'source_commit': '047ce3869da08f6ff536486acb15ace0867f4a29',
        'recipe_sha256': sha256(Path(__file__)), 'cases': rows})
    print(name, rows[-1]['screen_passes'], '/', len(scores), 'SDK/chunks/ceilings pass', flush=True)
write_json(HERE/'results/composed-quality.json', {
    'status': 'complete', 'source_commit': '047ce3869da08f6ff536486acb15ace0867f4a29',
    'recipe_sha256': sha256(Path(__file__)), 'cases': rows,
    'limits': ['Native Apple ARM64 only; no CPU clocks/hardware/listening result.',
               'Reuses049 state/hard-ceiling switch policy; discontinuity acceptance remains separate.',
               'Default/full-core legacy graph and common-core stdtanh unchanged.',
               'Shared proposals remain private/unpinned; API/package/cross-platform promotion not established.',
               'LUT error is sampled; optional Float plateau uses current-platform010/016 qualification.']})
