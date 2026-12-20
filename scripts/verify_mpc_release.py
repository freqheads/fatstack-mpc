#!/usr/bin/env python3
"""Audit the 0.2.19 release against frozen host results and SDK payload bytes."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIN = ROOT / 'mpc-skin'
PROJECT = SKIN / 'plugins/Fatstack'
EVIDENCE = SKIN / 'integration-v0219'
BUILT = PROJECT / 'build/FreqHeads - VST - Fatstack'
VERSION = '0.2.19'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return digest(path.read_bytes())


def main():
    reports = {}
    for name, base in [('core-checks', ROOT), ('host-checks', SKIN), ('popup-checks', SKIN)]:
        report = json.loads((EVIDENCE / name / 'results.json').read_text())
        assert report['status'] == 'PASS' and not report['source_changed_during_checks'], name
        for source, expected in report['source_files_sha256'].items():
            path = Path(source)
            assert file_sha(path if path.is_absolute() else base / path) == expected, source
        reports[name] = report['status']
    native = file_sha(PROJECT / 'build/native/fatstack.dylib')
    assert native == json.loads((EVIDENCE / 'host-checks/results.json').read_text())['built_native_sha256']
    metadata = json.loads((BUILT / 'plugin.json').read_text())
    assert (metadata['name'], metadata['manufacturer'], metadata['version'], metadata['uid']) == ('Fatstack', 'FreqHeads', VERSION, 'CnFs')
    assets = {p.name: file_sha(p) for p in (PROJECT / 'skins').iterdir() if p.is_file()}
    assert assets == {p.name: file_sha(p) for p in (BUILT / 'Plugin Skins').iterdir() if p.is_file()}
    assert (BUILT / 'Content/LICENSE.txt').read_bytes() == (ROOT / 'LICENSE').read_bytes()
    assert 'MIT License' in (ROOT / 'LICENSE').read_text()
    archives = [SKIN / f'dist/fatstack-{VERSION}-mpc.zip',
                *sorted((SKIN / f'dist/openmpc-{VERSION}').glob('*.zip'))]
    assert len(archives) == 4
    packages = {}
    for archive in archives:
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            names = [n for n in z.namelist() if not n.endswith('/')]
            assert all(not n.startswith('/') and '..' not in n.split('/') for n in names)
            for asset, expected in assets.items():
                found = [n for n in names if n.endswith('/Plugin Skins/' + asset)]
                assert len(found) == 1 and digest(z.read(found[0])) == expected, (archive, asset)
            for notice in ('LICENSE.txt', 'THIRD_PARTY_NOTICES.txt', 'MPC-SDK-LICENSE.txt', 'OPENMPC-TOOLS-LICENSE.txt'):
                found = [n for n in names if n.endswith('/Content/' + notice)]
                assert len(found) == 1 and z.read(found[0]) == (PROJECT / 'Content' / notice).read_bytes()
            arches = ['arm32'] if archive.name.endswith('armv7.zip') else ['arm64'] if archive.name.endswith('aarch64.zip') else ['arm32', 'arm64']
            for arch in arches:
                found = [n for n in names if n.endswith('/VST/fatstack-' + arch + '.so')]
                assert len(found) == 1 and z.read(found[0]) == (BUILT / 'VST' / ('fatstack-' + arch + '.so')).read_bytes()
            if archive.name.endswith(('armv7.zip', 'aarch64.zip')):
                manifests = [n for n in names if n.endswith('/mpc-plugin.json') and '/portable/' not in n]
                assert len(manifests) == 1
                manifest = json.loads(z.read(manifests[0]))
                assert manifest['id'] == 'fatstack' and manifest['version'] == VERSION
        packages[archive.name] = {'sha256': file_sha(archive), 'bytes': archive.stat().st_size}
    for arch in ('armv7', 'aarch64'):
        log = (EVIDENCE / f'catalog-check-{arch}.txt').read_text()
        assert log.rstrip().endswith('OK: fatstack 0.2.19 (5 warnings)')
    result = {'status': 'PASS', 'version': VERSION, 'name': 'Fatstack', 'manufacturer': 'FreqHeads',
              'uid': 'CnFs', 'parameter_count': 17, 'raw_core': '0.2.6; display metadata updated',
              'native_sha256': native, 'checks': reports, 'packages': packages,
              'skin_files_sha256': assets,
              'hardware': '0.2.18 popup behavior confirmed on MPC XL / OS 3.11.0.12; exact 0.2.19 not installed',
              'warnings': 'Five established 127-frame filmstrips exceed 16384 pixels; no checker errors.'}
    (EVIDENCE / 'RELEASE-CHECKS.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'packages': packages}, indent=2))


if __name__ == '__main__':
    main()
