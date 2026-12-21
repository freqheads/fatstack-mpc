#!/usr/bin/env python3
"""Build the released Fatstack MPC skin in an isolated local project directory."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--stage', type=Path, default=ROOT / 'build-mpc/Fatstack')
    args = parser.parse_args()
    sdk, stage = args.sdk.resolve(), args.stage.resolve()
    if not (sdk / 'tools/build.py').is_file():
        parser.error('Missing MPC Plugin SDK tools/build.py')
    if stage.exists():
        parser.error('Choose an unused --stage directory: ' + str(stage))
    shutil.copytree(ROOT / 'mpc-skin/plugins/Fatstack', stage,
                    ignore=shutil.ignore_patterns('build', 'dist', '__pycache__'))
    def run(*command):
        subprocess.run(list(map(str, command)), check=True)
    run(sys.executable, '-m', 'dsp_lab.cpp', sdk, stage)
    run(sys.executable, sdk / 'tools/validate.py', stage)
    extension = '.dylib' if sys.platform == 'darwin' else '.dll' if sys.platform == 'win32' else '.so'
    run(sys.executable, ROOT / 'mpc-skin/tests/meter_aware_host.py', '--sdk', sdk,
        '--python', sys.executable, '--plugin', stage / ('build/native/fatstack' + extension))
    print('Build output:', stage / 'build')
    print('No device installation performed.')

if __name__ == '__main__':
    main()
