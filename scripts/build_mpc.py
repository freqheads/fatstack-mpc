#!/usr/bin/env python3
"""Build the released Fatstack MPC skin in an isolated local project directory."""
import argparse
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--stage', type=Path, default=ROOT / 'build-mpc/Fatstack')
    parser.add_argument('--cmsis', type=Path, help='Pinned CMSIS-DSP source required by the default adaptive profile (f32 limiter kernels, plus f64 legacy-state kernels)')
    parser.add_argument('--sdk-python', type=Path, help='SDK Python containing ziglang (defaults to the SDK tool environment)')
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument('--legacy-whole-core-oversampling', action='store_true', help='Comparison profile: use the previous fixed whole-core oversampling graph')
    profiles.add_argument('--experimental-limiter-island', action='store_true', help='Comparison profile: fixed limiter-only oversampling without adaptation')
    profiles.add_argument('--experimental-auto-oversampling', action='store_true', help='Compatibility alias for the default adaptive-ceiling profile')
    args = parser.parse_args()
    sdk, stage = args.sdk.resolve(), args.stage.resolve()
    if not (sdk / 'tools/build.py').is_file():
        parser.error('Missing MPC Plugin SDK tools/build.py')
    if stage.exists():
        parser.error('Choose an unused --stage directory: ' + str(stage))
    adaptive = not args.legacy_whole_core_oversampling
    if adaptive and not args.cmsis:
        parser.error('Adaptive/fixed limiter builds require --cmsis at the documented immutable revision')
    shutil.copytree(ROOT / 'mpc-skin/plugins/Fatstack', stage,
                    ignore=shutil.ignore_patterns('build', 'dist', '__pycache__', '.DS_Store'))
    def run(*command):
        subprocess.run(list(map(str, command)), check=True)
    from dsp_lab.cpp import run_mpc_build
    sdk_python = args.sdk_python or sdk / '.sdk-tools/zigenv/bin/python'
    if not sdk_python.is_file():
        parser.error('Pass --sdk-python pointing to the Python environment containing ziglang')
    profile_flags = []
    profile = 'released whole-core oversampling'
    if adaptive:
        profile_flags.append('-DFATSTACK_LIMITER_ISLAND=1')
        profile = 'fixed limiter island (comparison)'
    if adaptive and not args.experimental_limiter_island:
        profile_flags.append('-DFATSTACK_ISLAND_AUTO=1')
        profile = 'adaptive limiter island (1x default; 2x/4x/8x ceilings)'
    target_flags = {}
    backends = {'native': 'legacy', 'arm32': 'legacy', 'arm64': 'legacy'}
    if args.cmsis:
        from dsp_lab.cmsis import compile_f64, compile_f32
        pin = '6c27d38bd524ad829e20b2f95d6e792bea6b9b52'
        base = ('-O2', '-ffp-contract=off', '-fno-fast-math', '-fPIC', '-fvisibility=hidden', '-fno-omit-frame-pointer')
        builds = {}
        for target in (('native', 'arm32', 'arm64') if adaptive else ('native', 'arm64')):
            architecture = () if target == 'native' else (('-target', 'arm-linux-gnueabihf.2.31', '-mcpu=cortex_a17') if target == 'arm32' else ('-target', 'aarch64-linux-gnu.2.31', '-mcpu=cortex_a55'))
            neon = target in ('arm32', 'arm64') or platform.machine().lower() in ('arm64', 'aarch64')
            built = compile_f64(args.cmsis, stage / 'cmsis-objects' / target,
                compiler=(str(sdk_python), '-m', 'ziglang', 'cc'), flags=base + architecture,
                neon=neon, expected_revision=pin)
            target_flags[target] = ['-DFATSTACK_FIR_BACKEND=2', *built['defines'], *built['include_flags'],
                                    *[obj['path'] for obj in built['objects']]]
            backends[target] = 'CMSIS f64'
            builds[target] = {'f64': built}
            if adaptive:
                single = compile_f32(args.cmsis, stage / 'cmsis-objects' / target / 'f32',
                    compiler=(str(sdk_python), '-m', 'ziglang', 'cc'), flags=base + architecture,
                    neon=neon, expected_revision=pin)
                target_flags[target].extend(obj['path'] for obj in single['objects'])
                builds[target]['f32'] = single
                backends[target] = 'CMSIS f32 limiter; f64 legacy-state graph'
        (stage / 'build').mkdir(exist_ok=True)
        (stage / 'build/fir-backends.json').write_text(json.dumps({'backends': backends, 'processing_profile': profile, 'cmsis_revision': pin,
            'kernels': builds}, indent=2) + '\n')
        shutil.copy2(args.cmsis / 'LICENSE', stage / 'Content/CMSIS-DSP-LICENSE.txt')
    result = run_mpc_build(sdk, [str(stage), '--zig', str(sdk_python)],
        extra_flags=('-ffp-contract=off', '-fno-fast-math', '-fno-omit-frame-pointer', *profile_flags), target_flags=target_flags)
    if result:
        raise SystemExit(result)
    run(sys.executable, sdk / 'tools/validate.py', stage)
    extension = '.dylib' if sys.platform == 'darwin' else '.dll' if sys.platform == 'win32' else '.so'
    run(sys.executable, ROOT / 'mpc-skin/tests/meter_aware_host.py', '--sdk', sdk,
        '--python', sdk_python, '--plugin', stage / ('build/native/fatstack' + extension))
    print('Processing profile:', profile)
    print('FIR backends:', json.dumps(backends))
    print('Build output:', stage / 'build')
    print('No device installation performed.')

if __name__ == '__main__':
    main()
