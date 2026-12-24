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
    parser.add_argument('--cmsis', type=Path, help='Pinned CMSIS-DSP source: enables the tested f64 FIR on native/ARM64; ARM32 retains the legacy FIR')
    parser.add_argument('--sdk-python', type=Path, help='SDK Python containing ziglang (defaults to the SDK tool environment)')
    parser.add_argument('--experimental-limiter-island', action='store_true', help='Opt-in study profile: base-rate legacy core and oversampled limiter only')
    parser.add_argument('--experimental-auto-oversampling', action='store_true', help='Implies limiter island; nonzero Oversampling requests use the conservative automatic2x/8x policy (UI remains experimental)')
    args = parser.parse_args()
    sdk, stage = args.sdk.resolve(), args.stage.resolve()
    if not (sdk / 'tools/build.py').is_file():
        parser.error('Missing MPC Plugin SDK tools/build.py')
    if stage.exists():
        parser.error('Choose an unused --stage directory: ' + str(stage))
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
    if args.experimental_limiter_island or args.experimental_auto_oversampling:
        profile_flags.append('-DFATSTACK_LIMITER_ISLAND=1')
        profile = 'experimental limiter island'
    if args.experimental_auto_oversampling:
        profile_flags.append('-DFATSTACK_ISLAND_AUTO=1')
        profile = 'experimental conservative auto limiter island'
    target_flags = {}
    backends = {'native': 'legacy', 'arm32': 'legacy', 'arm64': 'legacy'}
    if args.cmsis:
        from dsp_lab.cmsis import compile_f64
        pin = '6c27d38bd524ad829e20b2f95d6e792bea6b9b52'
        base = ('-O2', '-ffp-contract=off', '-fno-fast-math', '-fPIC', '-fvisibility=hidden', '-fno-omit-frame-pointer')
        builds = {}
        for target in ('native', 'arm64'):
            architecture = () if target == 'native' else ('-target', 'aarch64-linux-gnu.2.31', '-mcpu=cortex_a55')
            neon = target == 'arm64' or platform.machine().lower() in ('arm64', 'aarch64')
            built = compile_f64(args.cmsis, stage / 'cmsis-objects' / target,
                compiler=(str(sdk_python), '-m', 'ziglang', 'cc'), flags=base + architecture,
                neon=neon, expected_revision=pin)
            target_flags[target] = ['-DFATSTACK_FIR_BACKEND=2', *built['defines'], *built['include_flags'],
                                    *[obj['path'] for obj in built['objects']]]
            backends[target] = 'CMSIS f64'
            builds[target] = built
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
