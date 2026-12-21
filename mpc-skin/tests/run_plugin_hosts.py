#!/usr/bin/env python3
"""Validate the built skin ABI, cached controls, legacy state, and sanitizers."""
from dsp_lab.cpp import get_include
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SKIN = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--plugin',type=Path,help='built native library, including an isolated stage')
    parser.add_argument('--python', type=Path, required=True)
    parser.add_argument('--old-v023', type=Path, required=True)
    parser.add_argument('--old-v024', type=Path, required=True)
    parser.add_argument('--old-meter-baseline', type=Path, required=True)
    parser.add_argument('--old-gain-baseline', type=Path,
                        help='optional old 17-parameter, 48-span native binary for Gain migration regressions')
    parser.add_argument('--audio-baseline', type=Path,
                        help='same-core native audio control; historical meter baseline remains the negative recovery control')
    parser.add_argument('--audio-baseline-source', type=Path,
                        help='frozen source directory for the matching sanitizer audio control')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    sdk = args.sdk.resolve()
    plugin = args.plugin.resolve() if args.plugin else SKIN / 'plugins/Fatstack/build/native/fatstack.dylib'
    audio_baseline = args.audio_baseline.resolve() if args.audio_baseline else args.old_meter_baseline.resolve()
    if bool(args.audio_baseline) != bool(args.audio_baseline_source):
        parser.error('--audio-baseline and --audio-baseline-source must be supplied together')
    baseline_source_hashes = ({path.name:digest(path) for path in args.audio_baseline_source.iterdir()
                              if path.suffix in ('.h','.cpp')}
                             if args.audio_baseline_source else {})
    audio_baseline_sha = digest(audio_baseline)
    env = os.environ.copy()
    env['ZIG_GLOBAL_CACHE_DIR'] = str(sdk.parent / '.zig-global-cache-fatstack021')
    env['ZIG_LOCAL_CACHE_DIR'] = str(args.output.resolve() / '.zig-cache')
    records = []

    def run(name, command, expected=0, error_contains=None):
        result = subprocess.run([str(x) for x in command], text=True, capture_output=True, env=env)
        output = result.stdout + result.stderr
        (args.output / (name + '.log')).write_text(output)
        good = result.returncode == expected and (error_contains is None or error_contains in output)
        records.append({'check': name, 'command': [str(x) for x in command],
                        'exit_code': result.returncode, 'expected_exit_code': expected,
                        'expected_error_contains': error_contains, 'status': 'PASS' if good else 'FAIL'})
        if not good:
            raise RuntimeError(name + ' failed; see its saved log')
        print(name, 'PASS', flush=True)

    source_files = [SKIN / 'plugins/Fatstack/src/Fatstack.cpp', SKIN / 'plugins/Fatstack/src/FatstackCore.h',
                    SKIN / 'plugins/Fatstack/src/FastApproxMath.h', SKIN / 'CORE-SYNC.json',
                    SKIN / 'tests/preset_host.cpp', SKIN / 'tests/meter_notifications.cpp',
                    SKIN / 'tests/gain_state_host.cpp',
                    SKIN / 'plugins/Fatstack/src/FloatGainMapping.h',
                    SKIN / 'plugins/Fatstack/src/ColorFilter.h', SKIN / 'plugins/Fatstack/src/ColorRamp.h',
                    SKIN / 'tests/meter_idle.cpp',
                    SKIN / 'tests/meter_aware_host.py', Path(__file__)]
    source_files += list((SKIN/'plugins/Fatstack/src').glob('*.h'))
    hashes = {str(file.relative_to(SKIN)): digest(file) for file in source_files}
    native_sha = digest(plugin)
    common = ['clang++', '-std=c++17', '-I'+str(get_include()), '-O2', '-ffp-contract=off', '-fno-omit-frame-pointer',
              '-isystem', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
              '-I' + str(sdk / 'framework')]
    failure = None
    with tempfile.TemporaryDirectory(prefix='fatstack-built-hosts-') as temporary:
        temporary = Path(temporary)
        try:
            run('meter-aware-host', [sys.executable, SKIN / 'tests/meter_aware_host.py',
                                    '--sdk', sdk, '--python', args.python.absolute(), '--plugin', plugin])
            if args.old_gain_baseline:
                gain_host = temporary / 'gain_state_host'
                run('compile-gain-state-host', [*common, SKIN / 'tests/gain_state_host.cpp', '-o', gain_host])
                run('gain-state-native', [gain_host, args.old_gain_baseline.resolve(), plugin, args.output / 'gain-state-native.json'])
            preset = temporary / 'preset_host'
            run('compile-preset-host', [*common, SKIN / 'tests/preset_host.cpp', '-o', preset])
            run('negative-control-v024-preset-refresh', [preset, args.old_v024.resolve(), '--refresh-only'], expected=1,
                error_contains='Preset selection did not publish all seven screen controls')
            run('preset-host-native', [preset, plugin])
            meter = temporary / 'meter_host'
            run('compile-meter-host', [*common, SKIN / 'tests/meter_notifications.cpp', '-o', meter])
            run('meter-host-native-and-legacy-state', [meter, plugin, args.old_v023.resolve()])
            idle = temporary / 'meter_idle'
            run('compile-meter-idle-host', [*common, SKIN / 'tests/meter_idle.cpp', '-o', idle])
            run('negative-control-v0210-meter-wake', [idle, args.old_meter_baseline.resolve()], expected=1,
                error_contains='Meters did not recover after idle without reopening the editor')
            if args.audio_baseline:
                run('negative-control-same-core-meter-wake', [idle, audio_baseline], expected=1,
                    error_contains='Meters did not recover after idle without reopening the editor')
                run('expected-historical-core-audio-mismatch', [idle, plugin, args.old_meter_baseline.resolve()], expected=1,
                    error_contains='Meter changes altered audio')
            run('meter-idle-host-and-exact-audio', [idle, plugin, audio_baseline])
            sanitized_plugin = temporary / 'fatstack-sanitized.dylib'
            run('compile-sanitized-plugin', [*common, '-fsanitize=address,undefined', '-shared', '-dynamiclib',
                                            SKIN / 'plugins/Fatstack/src/Fatstack.cpp', '-o', sanitized_plugin])
            if args.old_gain_baseline:
                gain_asan = temporary / 'gain_state_sanitized'
                run('compile-sanitized-gain-state-host', [*common, '-fsanitize=address,undefined',
                    SKIN / 'tests/gain_state_host.cpp', '-o', gain_asan])
                run('gain-state-sanitized', [gain_asan, args.old_gain_baseline.resolve(), sanitized_plugin, args.output / 'gain-state-sanitized.json'])
            preset_asan = temporary / 'preset_host_sanitized'
            run('compile-sanitized-preset-host', [*common, '-fsanitize=address,undefined',
                                                SKIN / 'tests/preset_host.cpp', '-o', preset_asan])
            run('preset-host-sanitized', [preset_asan, sanitized_plugin])
            idle_asan = temporary / 'meter_idle_sanitized'
            run('compile-sanitized-meter-idle-host', [*common, '-fsanitize=address,undefined',
                                                    SKIN / 'tests/meter_idle.cpp', '-o', idle_asan])
            # Compare instrumented builds with identical FP/compiler options.
            # SDK native binaries may use FMA, unlike these -ffp-contract=off builds.
            baseline_sources = temporary / 'baseline-audio-control'
            baseline_sources.mkdir()
            for name in ('Fatstack.cpp', 'FatstackCore.h', 'FastApproxMath.h'):
                content = ((args.audio_baseline_source / name).read_bytes() if args.audio_baseline_source else
                           subprocess.check_output(['git', 'show', 'b043ecc:mpc-skin/plugins/Fatstack/src/' + name],
                                                   cwd=SKIN.parent))
                (baseline_sources / name).write_bytes(content)
            if args.audio_baseline_source:
                for path in args.audio_baseline_source.glob('*.h'):
                    (baseline_sources/path.name).write_bytes(path.read_bytes())
            baseline_asan = temporary / 'fatstack-baseline-sanitized.dylib'
            run('compile-sanitized-audio-baseline', [*common, '-fsanitize=address,undefined', '-shared', '-dynamiclib',
                                                   baseline_sources / 'Fatstack.cpp', '-o', baseline_asan])
            run('meter-idle-host-sanitized', [idle_asan, sanitized_plugin, baseline_asan])
        except RuntimeError as error:
            failure = str(error)
    unchanged = all(digest(SKIN / name) == value for name, value in hashes.items()) and digest(plugin) == native_sha
    unchanged = unchanged and digest(audio_baseline) == audio_baseline_sha
    if args.audio_baseline_source:
        unchanged = unchanged and all(digest(args.audio_baseline_source / name) == value
                                      for name, value in baseline_source_hashes.items())
    report = {'status': 'PASS' if failure is None and unchanged else 'FAIL', 'error': failure,
              'source_changed_during_checks': not unchanged, 'source_files_sha256': hashes,
              'built_native_sha256': native_sha,
              'audio_baseline': str(audio_baseline), 'audio_baseline_sha256': audio_baseline_sha,
              'audio_baseline_source_sha256': baseline_source_hashes,
              'legacy_binary_sha256': {'v023': digest(args.old_v023), 'v024': digest(args.old_v024),
                                       'meter_baseline': digest(args.old_meter_baseline)},
              'checks': records}
    (args.output / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
