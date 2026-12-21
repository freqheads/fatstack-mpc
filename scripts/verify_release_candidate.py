#!/usr/bin/env python3
"""Audit Fatstack's built MPC payload and release archives without a device."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PARAMETER_IDS = [
    'output', 'fatness', 'color', 'gain', 'oversampling', 'auto_gain', 'mix',
    'meter_in_l', 'meter_in_r', 'meter_out_l', 'meter_out_r',
    'clip_in_l', 'clip_in_r', 'clip_out_l', 'clip_out_r',
    'ui_oversampling_menu', 'ui_mix_popup',
]
PARAMETER_NAMES = [
    'Output', 'Fatness', 'Color', 'Gain', 'Oversampling', 'Auto Gain', 'Mix',
    'In L', 'In R', 'Out L', 'Out R', 'Clip In L', 'Clip In R',
    'Clip Out L', 'Clip Out R', 'Oversampling Menu', 'Mix Popup',
]
PROGRAMS = ['Init', 'House Bass', 'Drum Bus', 'Supersaw', 'Festival Drop',
            'Warm Vocals', 'Master Glue']
CORE_CHECKS = {'core_sync', 'core_parity', 'features', 'autogain', 'skin',
               'meter_clipping', 'lifecycle'}
HOST_CHECKS = {
    'meter-aware-host', 'compile-preset-host',
    'negative-control-v024-preset-refresh', 'preset-host-native',
    'compile-meter-host', 'meter-host-native-and-legacy-state',
    'compile-meter-idle-host', 'negative-control-v0210-meter-wake',
    'negative-control-same-core-meter-wake',
    'expected-historical-core-audio-mismatch', 'meter-idle-host-and-exact-audio',
    'compile-sanitized-plugin', 'compile-sanitized-preset-host',
    'preset-host-sanitized', 'compile-sanitized-meter-idle-host',
    'compile-sanitized-audio-baseline', 'meter-idle-host-sanitized',
}
GAIN_CHECKS = {'compile-gain-state-host', 'gain-state-native',
               'compile-sanitized-gain-state-host', 'gain-state-sanitized'}
EXPECTED_REJECTIONS = {
    'negative-control-v024-preset-refresh':
        'Preset selection did not publish all seven screen controls',
    'negative-control-v0210-meter-wake':
        'Meters did not recover after idle without reopening the editor',
    'negative-control-same-core-meter-wake':
        'Meters did not recover after idle without reopening the editor',
    'expected-historical-core-audio-mismatch': 'Meter changes altered audio',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def uid_word(value):
    """Normalize the SDK FourCC and OpenMPC hexadecimal UID representations."""
    assert isinstance(value, str), 'UID must be a FourCC or hexadecimal string'
    if re.fullmatch(r'(?:0[xX][0-9a-fA-F]{1,8}|[0-9a-fA-F]{8})', value):
        return int(value, 16)
    assert len(value) == 4 and all(32 <= ord(c) < 127 for c in value), 'Invalid FourCC/uint32 UID: ' + repr(value)
    return int.from_bytes(value.encode('ascii'), 'big')


def files_below(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob('*') if p.is_file()}


def verify_pins(report, base):
    assert report['status'] == 'PASS' and not report['source_changed_during_checks']
    assert report['source_files_sha256'], 'Missing test source fingerprints'
    for name, digest in report['source_files_sha256'].items():
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts, name
        assert sha((base / relative).read_bytes()) == digest, 'Changed test source: ' + name


def audit(build, archives, catalog_tools, validation):
    build, validation = build.resolve(), validation.resolve()
    project = ROOT / 'mpc-skin/plugins/Fatstack'
    assert files_below(build.parent.parent / 'src') == files_below(project / 'src'), 'Staged build source differs from release source'
    source_metadata = json.loads((project / 'plugin.json').read_text())
    metadata = json.loads((build / 'plugin.json').read_text())
    assert metadata == source_metadata, 'Built metadata differs from source'
    assert (metadata['name'], metadata['manufacturer'], metadata['uid']) == ('Fatstack', 'FreqHeads', 'CnFs')
    version = metadata['version']
    assert re.fullmatch(r'\d+\.\d+\.\d+', version), 'Use a three-part release version'
    major, minor, patch = map(int, version.split('.'))
    assert minor < 10 and patch < 100, 'Version is ambiguous in the existing integer convention'
    compiled_version = major * 1000 + minor * 100 + patch
    assert json.loads((ROOT / 'plugins/Fatstack/plugin.json').read_text())['version'] == version
    for name in ('CMakeLists.txt', 'desktop/CMakeLists.txt'):
        assert re.search(r'project\([^\n]*\bVERSION\s+' + re.escape(version) + r'\s',
                         (ROOT / name).read_text()), name
    wrapper = (project / 'src/Fatstack.cpp').read_text()
    for source in (ROOT / 'plugins/Fatstack/src/Fatstack.cpp', project / 'src/Fatstack.cpp'):
        assert int(re.search(r'info\.version\s*=\s*(\d+)', source.read_text()).group(1)) == compiled_version
    sync = json.loads((ROOT / 'mpc-skin/CORE-SYNC.json').read_text())
    assert sync['canonical_info_version'] == compiled_version
    assert sha((ROOT / sync['canonical_source']).read_bytes()) == sync['canonical_source_sha256']
    for name, digest in sync['generated_files_sha256'].items():
        assert sha((ROOT / 'mpc-skin' / name).read_bytes()) == digest, name

    params = json.loads((build.parent / 'params.json').read_text())
    assert (params['name'], params['vendor'], params['uid'], params['version']) == ('Fatstack', 'FreqHeads', 'CnFs', compiled_version)
    assert params['numPrograms'] == 7 and params['programs'] == PROGRAMS
    assert len(params['params']) == 17
    assert [p['index'] for p in params['params']] == list(range(17))
    assert [p['name'] for p in params['params']] == PARAMETER_NAMES
    assert [p['automatable'] for p in params['params']] == [True] * 7 + [False] * 10
    for p, default in zip(params['params'], [2 / 3, 0, 0, .5, 0, 0, 1] + [0] * 10):
        assert abs(p['default'] - default) < 1e-6, p['name']
    assert params['params'][4]['choices'] == ['1x', '2x', '4x', '8x']
    assert params['params'][4]['display'] == '1x'
    # The SDK host dump does not expose the string IDs. Check their declaration
    # order, including the two arrays expanded by the constructor's loops.
    constructor = wrapper.split('FatstackSkin() :', 1)[1].split('~FatstackSkin()', 1)[0]
    declared_ids = re.findall(r'(?:floatParam|choiceParam|boolParam)\("([^\"]+)"', constructor)
    for array in ('ids', 'clipIds'):
        values = re.search(r'const char\* ' + array + r'\[\]\s*=\s*\{([^}]+)\}', constructor).group(1)
        offset = 7 if array == 'ids' else 11
        declared_ids[offset:offset] = re.findall(r'"([^\"]+)"', values)
    assert declared_ids == PARAMETER_IDS
    factory = re.findall(r'addProgram\("([^\"]+)",\s*\{([^}]+)\}', constructor)
    assert [name for name, _ in factory] == PROGRAMS
    assert all(float(values.split(',')[4]) == 0 for _, values in factory)

    core = json.loads((validation / 'core-checks/results.json').read_text())
    hosts = json.loads((validation / 'host-checks/results.json').read_text())
    verify_pins(core, ROOT)
    verify_pins(hosts, ROOT / 'mpc-skin')
    assert core['wrapper_package_version'] == version
    assert len(core['checks']) == len(CORE_CHECKS)
    assert {c['test'] for c in core['checks']} == CORE_CHECKS
    assert all(c['status'] == 'PASS' and c['exit_codes'] and all(code == 0 for code in c['exit_codes']) for c in core['checks'])
    host_names = [c['check'] for c in hosts['checks']]
    assert len(host_names) == len(set(host_names)), 'Duplicate host check'
    assert set(host_names) in (HOST_CHECKS, HOST_CHECKS | GAIN_CHECKS)
    for check in hosts['checks']:
        name = check['check']
        expected = 1 if name in EXPECTED_REJECTIONS else 0
        assert check['status'] == 'PASS' and check['exit_code'] == check['expected_exit_code'] == expected, name
        log = (validation / 'host-checks' / (name + '.log')).read_text()
        if expected:
            assert check['expected_error_contains'] == EXPECTED_REJECTIONS[name]
            assert EXPECTED_REJECTIONS[name] in log, name
    native = build.parent / 'native' / ('fatstack.dylib' if sys.platform == 'darwin' else 'fatstack.dll' if sys.platform == 'win32' else 'fatstack.so')
    assert sha(native.read_bytes()) == hosts['built_native_sha256'], 'Host-tested native artifact changed'
    baseline = Path(hosts['audio_baseline'])
    assert sha(baseline.read_bytes()) == hosts['audio_baseline_sha256'], 'Audio control artifact changed'

    required = files_below(project / 'skins')
    assert required == files_below(build / 'Plugin Skins'), 'Built skin differs from source'
    dimensions = {}
    for name, data in required.items():
        if name.endswith('.png'):
            assert data.startswith(b'\x89PNG\r\n\x1a\n')
            width, height = struct.unpack('>II', data[16:24])
            assert max(width, height) < 16384, name
            dimensions[name] = [width, height]
    notices = files_below(project / 'Content')
    assert notices == files_below(build / 'Content'), 'Built notices differ from source'
    assert {'LICENSE.txt', 'THIRD_PARTY_NOTICES.txt', 'MPC-SDK-LICENSE.txt', 'OPENMPC-TOOLS-LICENSE.txt'} <= notices.keys()
    assert notices['LICENSE.txt'] == (ROOT / 'LICENSE').read_bytes()
    assert 'MIT License' in notices['LICENSE.txt'].decode()
    expected_archives = {f'Fatstack-{version}-mpc{suffix}.zip' for suffix in ('', '-sdk', '-armv7', '-aarch64')}
    assert len(archives) == 4 and {a.name for a in archives} == expected_archives
    packages = {}
    for archive in sorted(archives):
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            names = [n for n in z.namelist() if not n.endswith('/')]
            assert len(names) == len(set(names)), 'Duplicate archive entry'
            assert all(not n.startswith('/') and '..' not in n.split('/') and '\\' not in n for n in names)
            for folder, files in [('Plugin Skins', required), ('Content', notices)]:
                for name, data in files.items():
                    matches = [n for n in names if n.endswith('/' + folder + '/' + name)]
                    assert len(matches) == 1 and z.read(matches[0]) == data, (archive.name, name)
            arches = ['arm32'] if archive.name.endswith('armv7.zip') else ['arm64'] if archive.name.endswith('aarch64.zip') else ['arm32', 'arm64']
            binaries = {n for n in names if n.endswith('.so')}
            assert len(binaries) == len(arches), archive.name
            for arch in arches:
                suffix = '/VST/fatstack-' + arch + '.so'
                matches = [n for n in names if n.endswith(suffix)]
                assert len(matches) == 1 and z.read(matches[0]) == (build / suffix[1:]).read_bytes()
            plugin_jsons = [n for n in names if n.endswith('/plugin.json')]
            assert len(plugin_jsons) == 1
            packaged = json.loads(z.read(plugin_jsons[0]))
            assert all(packaged[key] == metadata[key] for key in ('name', 'manufacturer', 'version'))
            assert uid_word(packaged['uid']) == uid_word(metadata['uid']), 'Packaged plugin UID changed'
            for arch in arches:
                assert packaged['file32' if arch == 'arm32' else 'file64'] == metadata['file32' if arch == 'arm32' else 'file64']
            version_xml = [n for n in names if n.endswith('/version.xml')]
            assert len(version_xml) == 1 and z.read(version_xml[0]) == (build / 'version.xml').read_bytes()
            for name in (n for n in names if n.endswith('/mpc-plugin.json')):
                manifest = json.loads(z.read(name))
                assert (manifest['id'], manifest['version'], manifest['source_repo'], manifest['license']) == ('fatstack', version, 'freqheads/fatstack-mpc', 'MIT')
        checker = None
        if archive.name.endswith(('armv7.zip', 'aarch64.zip')):
            command = [sys.executable, str(catalog_tools / 'catalog_check.py'), str(archive), '--catalog', '--require-portable', '--expect-id', 'fatstack', '--expect-repo', 'freqheads/fatstack-mpc']
            checked = subprocess.run(command, capture_output=True, text=True, check=True)
            checker = (checked.stdout + checked.stderr).strip()
            assert checker == f'OK: fatstack {version} (0 warnings)', checker
        packages[archive.name] = {'sha256': sha(archive.read_bytes()), 'bytes': archive.stat().st_size, 'catalog_check': checker}

    source_files = ['CMakeLists.txt', 'desktop/CMakeLists.txt', 'plugins/Fatstack/plugin.json', 'plugins/Fatstack/src/Fatstack.cpp', 'mpc-skin/CORE-SYNC.json', 'mpc-skin/build_skin.py', 'mpc-skin/tests/skin_regressions.py', 'mpc-skin/tests/preset_host.cpp', 'mpc-skin/plugins/Fatstack/plugin.json', 'mpc-skin/skin-preview.png', 'tested.json', 'scripts/verify_release_candidate.py']
    source_files += [str(p.relative_to(ROOT)) for folder in ('src', 'skins', 'Content') for p in sorted((project / folder).rglob('*')) if p.is_file()]
    tested = json.loads((ROOT / 'tested.json').read_text())
    current_records = [r for r in tested if r['version'] == version]
    gen2 = [r for r in current_records if 'Gen2' in r.get('device', '')]
    hardware = {'status': 'Gen2 verified: user-reported functional test' if gen2 else 'Not verified for this version; no matching Gen2 user-confirmation record',
                'version': version, 'current_version_records': current_records,
                'historical_records': [r for r in tested if r['version'] != version],
                'scope': 'Version-specific user-reported functionality; no Gen1 or measured CPU claim.' if gen2 else 'The 1.0.0 hardware record does not verify this release; installation and user confirmation are pending.'}
    return {'status': 'PASS', 'version': version, 'compiled_version': compiled_version,
            'plugin': 'Fatstack', 'manufacturer': 'FreqHeads', 'uid': 'CnFs',
            'parameter_count': 17, 'parameter_ids': PARAMETER_IDS, 'factory_program_count': 7,
            'default_oversampling': '1x', 'factory_oversampling': '1x for all seven',
            'source_files_sha256': {name: sha((ROOT / name).read_bytes()) for name in source_files},
            'validation_reports_sha256': {name: sha((validation / name).read_bytes()) for name in ('core-checks/results.json', 'host-checks/results.json')},
            'native_sha256': sha(native.read_bytes()), 'skin_dimensions': dimensions,
            'packages': packages, 'core_checks': [c['test'] for c in core['checks']],
            'host_checks': host_names, 'hardware': hardware,
            'compiler_comparison': 'Exact audio checks use the host runner\'s pinned same-core control and matching instrumented compiler options; cross-compiler bitwise identity is not claimed.',
            'publication': 'Release publication is separate from this local artifact audit.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--archives', type=Path, nargs='+', required=True)
    parser.add_argument('--catalog-tools', type=Path, required=True)
    parser.add_argument('--validation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.build, args.archives, args.catalog_tools, args.validation)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('PASS: four archive payloads, source/artifact fingerprints, build metadata, textures and catalog checks')


if __name__ == '__main__':
    main()
