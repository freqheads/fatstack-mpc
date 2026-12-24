"""Record current identities of Fatstack's explicitly named research artifacts."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[1]


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh identity receipt required')
    resources = json.loads((STUDY / 'resources.json').read_text())
    files = {}
    missing = []

    def add(path, role):
        path = Path(path)
        if not path.is_file():
            missing.append({'path': str(path), 'role': role})
            return
        key = str(path.resolve())
        if key not in files:
            files[key] = {'sha256': sha256(path), 'bytes': path.stat().st_size, 'roles': []}
        if role not in files[key]['roles']:
            files[key]['roles'].append(role)

    for name, candidate in resources['round3_candidates'].items():
        for mode in ['default', 'fixed', 'adaptive']:
            if candidate.get(mode):
                add(candidate[mode], name + ':' + mode)
        stage = Path(candidate['adaptive']).parent
        for folder in [stage / 'src', stage / 'dsp-lab/src/dsp_lab/include']:
            if folder.is_dir():
                for path in sorted(folder.rglob('*')):
                    if path.suffix in {'.h', '.hpp', '.cpp', '.c'}:
                        add(path, name + ':current_source')
        for key in ['report', 'quality_report', 'cpu_report', 'package_report']:
            if candidate.get(key):
                add(STUDY / candidate[key], name + ':' + key)
    for role, path in {
        'released1x': resources['released'],
        'batch_host': '/private/tmp/fatstack-stable-island-final/host',
        'callback_host': '/private/tmp/fatstack-r3-callback-host',
        'fixture_recipe': ROOT / 'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py',
        'render_recipe': ROOT / 'experiments/adaptive-oversampling/run_study.py',
        'included_host_source': ROOT / 'experiments/adaptive-oversampling/host.cpp',
        'private_renderer_diagnostics': '/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py',
        'reference_records': '/private/tmp/fatstack-r2-084/actual-complete-records.npz',
        'capture_library': '/private/tmp/fatstack-r2-085/capture.dylib',
        'consumer_pin': ROOT / 'requirements-dsp-lab.txt',
        'resources': STUDY / 'resources.json',
    }.items():
        add(path, role)
    for folder in [HERE, STUDY / 'agents/050']:
        for path in sorted(folder.glob('*.py')):
            add(path, 'executed_or_retained_recipe')
    # Object identities come from executed build receipts, rather than a guessed vendor tree.
    for receipt in [HERE / 'results/balanced.json', STUDY / 'agents/050/result.json']:
        for command in json.loads(receipt.read_text()).get('commands', []):
            for value in command:
                if value.endswith('.o'):
                    add(value, 'compiled_vendor_object')
    write_json(args.output, {
        'status': 'complete' if not missing else 'missing_artifacts',
        'observed_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Post-run current artifact identity audit. This does not retroactively prove that an unrecorded prior run used these bytes. Primary reports retain their original execution-time provenance; the independent holdout requires a separate pre-execution lock.',
        'source_commit': resources['baseline_commit'],
        'files': files,
        'missing': missing,
        'limits': ['Local dense reference arrays are hashed, never embedded or added to Git.',
                   'Header tree inventory is not compiler dependency tracing or proof of package reconstruction.',
                   'This receipt does not establish numerical, CPU, MPC or listening acceptance.'],
    })
    print(len(files), 'artifact identities;', len(missing), 'missing')


if __name__ == '__main__':
    main()
