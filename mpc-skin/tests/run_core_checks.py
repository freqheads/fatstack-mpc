#!/usr/bin/env python3
"""Run recorded sanitizer/parity checks for a synchronized skin/core snapshot."""
from dsp_lab.cpp import get_include
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SKIN = Path(__file__).resolve().parents[1]
REPOSITORY = SKIN.parent
sys.path.insert(0, str(REPOSITORY / 'scripts'))
from audio_test import run_case


def fingerprints():
    files = [REPOSITORY / 'plugins/Fatstack/src/Fatstack.cpp',
             REPOSITORY / 'plugins/Fatstack/src/FastApproxMath.h',
             REPOSITORY / 'plugins/Fatstack/src/FloatGainMapping.h',
             REPOSITORY / 'plugins/Fatstack/src/DynamicsMath.h',
             REPOSITORY / 'plugins/Fatstack/src/ControlTargets.h',
             REPOSITORY / 'plugins/Fatstack/src/ControlSmoothing.h',
             REPOSITORY / 'plugins/Fatstack/src/HighpassControl.h',
             REPOSITORY / 'plugins/Fatstack/src/HighpassTarget.h',
             REPOSITORY / 'plugins/Fatstack/src/ColorFilter.h',
             REPOSITORY / 'plugins/Fatstack/src/ColorRamp.h',
             SKIN / 'plugins/Fatstack/src/Fatstack.cpp',
             SKIN / 'plugins/Fatstack/src/FatstackCore.h',
             SKIN / 'plugins/Fatstack/src/FastApproxMath.h',
             SKIN / 'plugins/Fatstack/src/FloatGainMapping.h',
             SKIN / 'plugins/Fatstack/src/DynamicsMath.h',
             SKIN / 'plugins/Fatstack/src/ControlTargets.h',
             SKIN / 'plugins/Fatstack/src/ControlSmoothing.h',
             SKIN / 'plugins/Fatstack/src/HighpassControl.h',
             SKIN / 'plugins/Fatstack/src/HighpassTarget.h',
             SKIN / 'plugins/Fatstack/src/ColorFilter.h',
             SKIN / 'plugins/Fatstack/src/ColorRamp.h',
             SKIN / 'plugins/Fatstack/plugin.json', SKIN / 'CORE-SYNC.json',
             SKIN / 'sync_core.py', *sorted((SKIN / 'tests').glob('*.cpp')),
             *sorted((SKIN / 'tests').glob('*.py'))]
    files = [file for file in files if file.name != 'host_sim_meter_aware.cpp']
    return {str(file.relative_to(REPOSITORY)): hashlib.sha256(file.read_bytes()).hexdigest()
            for file in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='fresh evidence directory')
    parser.add_argument('--tests', nargs='+', choices=('core_sync', 'core_parity', 'features', 'autogain', 'skin', 'meter_clipping', 'lifecycle'),
                        default=['core_sync', 'core_parity', 'features', 'skin', 'lifecycle'])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    before = fingerprints()
    records = []
    with tempfile.TemporaryDirectory(prefix='fatstack-core-checks-') as temporary:
        for name in args.tests:
            log = args.output / (name + '.log')
            commands = []
            if name in ('core_sync', 'skin'):
                commands.append([sys.executable, str(SKIN / 'tests' / ('core_sync.py' if name == 'core_sync' else 'skin_regressions.py'))])
            else:
                binary = Path(temporary) / name
                sources = [str(SKIN / 'tests' / (name + '.cpp'))]
                if name == 'core_parity':
                    sources.append(str(SKIN / 'tests/canonical_bridge.cpp'))
                commands.append(['clang++', '-std=c++17', '-I'+str(get_include()), '-O2', '-ffp-contract=off',
                                 '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                                 '-isystem', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                                 '-I' + str(args.sdk.resolve() / 'framework'), *sources, '-o', str(binary)])
                commands.append([str(binary)])
            start = time.monotonic()
            record = {'test': name, 'commands': commands, 'exit_codes': []}
            with log.open('w') as stream:
                for command in commands:
                    result = run_case(command, stdout=stream, stderr=subprocess.STDOUT)
                    record['exit_codes'].append(result.returncode)
                    if result.returncode:
                        break
            record['elapsed_seconds'] = time.monotonic() - start
            record['status'] = 'PASS' if all(code == 0 for code in record['exit_codes']) else 'FAIL'
            records.append(record)
            print(name, record['status'], flush=True)
            if record['status'] != 'PASS':
                break
    after = fingerprints()
    report = {'status': 'PASS' if len(records) == len(args.tests) and all(x['status'] == 'PASS' for x in records)
              and before == after else 'FAIL',
              'source_changed_during_checks': before != after, 'source_files_sha256': before,
              'wrapper_package_version': json.loads((SKIN / 'plugins/Fatstack/plugin.json').read_text())['version'],
              'checks': records}
    (args.output / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
