"""Qualify private DSP Lab packages for the two later Fatstack candidates."""
from pathlib import Path
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('/private/tmp/fatstack-r3-coherent-contiguous-package')
REPORT = HERE / 'results/coherent-contiguous-package.json'
BUILD_PYTHON = '/private/tmp/fatstack-r3-package-venv/bin/python'
if OUT.exists() or REPORT.exists():
    raise SystemExit('Fresh package output and report required')
OUT.mkdir()
result = {'status': 'running', 'packages': {}, 'commands': [], 'limits': [
    'Private packages only; no dependency pin, shared checkout or production changes.',
    'One private coherent shared tree builds both controller variants; nothing is published or pinned.',
    'Optional Python renderer diagnostics are audited separately and are not added to these wheels.',
    'Package closure and numerical preservation do not establish CPU, MPC or listening acceptance.',
]}
write_json(HERE / 'coherent-contiguous-package-plan.json', {
    'candidates': ['contiguous', 'balanced_contiguous'],
    'method': 'Copy each frozen private shared tree, build wheel and sdist offline, install wheel in a fresh environment, compile all three wrapper variants using only installed generic headers, compare complete stereo records against source builds, run each source shared suite.',
    'controls': 'Existing original four workload recipes, events enabled, 37/511 callbacks, all four factors; no fitting or trimming.',
    'isolation': 'No network, production changes, shared checkout changes or CPU timing.',
})


def run(command, **kwargs):
    result['commands'].append(command)
    proc = subprocess.run(command, capture_output=True, text=True, **kwargs)
    receipt = {'command': command, 'returncode': proc.returncode,
               'stdout': proc.stdout, 'stderr': proc.stderr}
    if proc.returncode:
        result['failed_command'] = receipt
        raise subprocess.CalledProcessError(proc.returncode, command, proc.stdout, proc.stderr)
    return receipt


try:
    spec = importlib.util.spec_from_file_location('r3_package_fixture', ROOT / 'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
    recipe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recipe)
    specs = {'coherent': (Path('/private/tmp/fatstack-r3-balanced-contiguous'), HERE / 'results/balanced-contiguous.json')}
    for name, (original, build_report) in specs.items():
        dest = OUT / name
        tree = dest / 'dsp-lab'
        shutil.copytree(original / 'dsp-lab', tree, ignore=shutil.ignore_patterns('build', 'dist', '*.egg-info', '__pycache__', '.git'))
        pkg = result['packages'][name] = {'source_stage': str(original), 'source_build_report_sha256': sha256(build_report)}
        pkg['build'] = run([BUILD_PYTHON, '-m', 'build', '--no-isolation', '--outdir', str(dest / 'dist')], cwd=tree)
        wheel, = (dest / 'dist').glob('*.whl')
        sdist, = (dest / 'dist').glob('*.tar.gz')
        headers = sorted((tree / 'src/dsp_lab/include').rglob('*.hpp'))
        with zipfile.ZipFile(wheel) as archive, tarfile.open(sdist) as source_archive:
            wheel_names = set(archive.namelist())
            source_names = source_archive.getnames()
            missing_wheel = [str(p.relative_to(tree / 'src')) for p in headers if str(p.relative_to(tree / 'src')) not in wheel_names]
            missing_sdist = [str(p.relative_to(tree)) for p in headers if not any(n.endswith('/' + str(p.relative_to(tree))) for n in source_names)]
        assert not missing_wheel and not missing_sdist
        pkg['header_closure'] = {'header_count': len(headers), 'missing_wheel': missing_wheel, 'missing_sdist': missing_sdist}
        pkg['artifacts'] = {str(p): sha256(p) for p in [wheel, sdist]}
        run(['python3', '-m', 'venv', str(dest / 'wheel-venv')])
        wheel_python = str(dest / 'wheel-venv/bin/python')
        pkg['install'] = run([wheel_python, '-m', 'pip', 'install', '--no-index', '--no-deps', str(wheel)])
        locate = run([wheel_python, '-c', 'from pathlib import Path;import dsp_lab;print(Path(dsp_lab.__file__).parent/"include")'])
        include = Path(locate['stdout'].strip())
        assert 'site-packages' in str(include)
        assert all(sha256(p) == sha256(include / p.relative_to(tree / 'src/dsp_lab/include')) for p in headers)
        pkg['installed_include'] = str(include)
        libraries = {}
        wrapper_commands = json.loads(build_report.read_text())['commands'] + json.loads((HERE / 'results/sparse-contiguous.json').read_text())['commands']
        for command in wrapper_commands:
            if '-dynamiclib' not in command:
                continue
            cmd = [v for v in command if not (v.startswith('-I') and '/dsp-lab/' in v)]
            cmd.insert(1, '-I' + str(include))
            old_binary = Path(cmd[cmd.index('-o') + 1])
            variant = old_binary.parent.name
            new_binary = dest / ('wheel-' + variant + '-' + old_binary.name)
            cmd[cmd.index('-o') + 1] = str(new_binary)
            run(cmd)
            libraries[variant + ':' + old_binary.stem] = (old_binary, new_binary)
        assert len(libraries) == 6 and {n.split(':')[-1] for n in libraries} == {'default', 'fixed', 'adaptive'}
        pkg['libraries'] = {n: {'source': str(old), 'wheel': str(new), 'source_sha256': sha256(old), 'wheel_sha256': sha256(new)} for n, (old, new) in libraries.items()}
        rows = pkg['audio_cases'] = []
        for workload in ['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake']:
            x, controls = recipe.workload(workload, 48000)
            for block in [37, 511]:
                for factor in ['1x', '2x', '4x', '8x']:
                    for mode, (old, new) in libraries.items():
                        def render(binary):
                            return recipe.study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'), plugin=binary), x, 48000, block, controls, factor, True)[0]
                        metric = recipe.study.score(render(old), render(new), 48000)
                        rows.append({'workload': workload, 'block': block, 'factor': factor, 'mode': mode, 'metrics': metric})
                        assert metric['unequal_float_words'] == 0
        contract_command = json.loads((HERE / 'results/sparse-contiguous-first-contract.json').read_text())['compile']['command']
        contract_command = [v for v in contract_command if not(v.startswith('-I') and '/dsp-lab/' in v)]
        contract_command.insert(1, '-I' + str(include))
        for label, source in [('sparse_contract', 'sparse_contiguous_test.cpp'), ('window_contract', 'monotonic_window_test.cpp')]:
            cmd = [v.replace('/private/tmp/fatstack-r3-contiguous/dsp-lab/tests/cpp/sparse_contiguous_test.cpp', str(tree / 'tests/cpp' / source)).replace('/private/tmp/fatstack-r3-contiguous/contract', str(dest / label)) for v in contract_command]
            run(cmd)
            pkg[label] = run([str(dest / label)])
        env = os.environ.copy()
        env['PYTHONPATH'] = str(tree / 'src')
        env['CPLUS_INCLUDE_PATH'] = '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1'
        pkg['shared_suite'] = run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=tree, env=env)
        pkg['summary'] = {'complete_audio_records': len(rows), 'word_exact_records': sum(r['metrics']['unequal_float_words'] == 0 for r in rows)}
        write_json(REPORT, result)
        print(name, pkg['summary'], flush=True)
    result['status'] = 'complete'
except Exception as exc:
    result['status'] = 'failed'
    result['error'] = str(exc)
    raise
finally:
    result['recipe_sha256'] = sha256(Path(__file__))
    write_json(REPORT, result)
