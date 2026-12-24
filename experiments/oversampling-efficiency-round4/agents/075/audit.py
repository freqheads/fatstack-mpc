"""Worker 075: bounded, read-only historical evidence audit plus owned cleanup probe."""
import gzip
import json
import os
from pathlib import Path
import tempfile
from dsp_lab.workspace import audio_workspace
from dsp_lab.provenance import sha256, toolchain

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
STAGE = Path('/private/tmp/fatstack-r4-075')
PREV = ROOT / 'experiments/oversampling-fidelity-round3'
STUDY = ROOT / 'experiments/oversampling-efficiency-round4'

def inventory(root):
    files = []
    for p in sorted(root.rglob('*')):
        if p.is_file() and not p.is_symlink():
            files.append({'path': str(p), 'bytes': p.stat().st_size})
    return {'files': len(files), 'logical_bytes': sum(x['bytes'] for x in files),
            'audio_or_dense': [x for x in files if Path(x['path']).suffix.lower() in
                               ('.wav', '.aif', '.aiff', '.f32', '.f64', '.npy', '.npz', '.pcm', '.raw')]}

receipt_path = PREV / 'coordinator/results/scalar-archives.json'
cleanup_path = PREV / 'coordinator/results/derived-audio-cleanup.json'
receipt = json.loads(receipt_path.read_text())
cleanup = json.loads(cleanup_path.read_text())
old_inventory_path = ROOT / cleanup['inventory']
old_inventory = json.loads(old_inventory_path.read_text())
tempfile.tempdir = str(STAGE)
before = inventory(STAGE)
samples = []
for index in [0, 1, 2, len(receipt['entries']) - 1]:
    e = receipt['entries'][index]
    p = ROOT / e['archive']
    with audio_workspace() as folder:
        decoded = folder / 'decoded-scalar'
        with gzip.open(p, 'rb') as source, decoded.open('wb') as target:
            while chunk := source.read(1024 * 1024):
                target.write(chunk)
        if '.jsonl.' in p.name:
            with decoded.open() as stream:
                count = sum(1 for line in stream if json.loads(line) is not None)
        else:
            data = json.loads(decoded.read_text())
            count = len(data)
        samples.append({'archive': e['archive'], 'archive_sha256': sha256(p),
                        'archive_hash_matches': sha256(p) == e['archive_sha256'],
                        'decompressed_sha256': sha256(decoded),
                        'decompressed_hash_matches': sha256(decoded) == e['source_sha256'] == e['decompressed_sha256'],
                        'parsed_records': count, 'expected_records': e['scalar_records'],
                        'original_source_exists': Path(e['source']).exists(),
                        'decoded_workspace': str(folder)})
    samples[-1]['decoded_workspace_removed'] = not folder.exists()

negative = {}
try:
    with audio_workspace() as folder:
        marker = folder / 'disposable-output.f32'
        marker.write_bytes(bytes(4096))
        negative = {'path': str(folder), 'marker_bytes': marker.stat().st_size,
                    'marker_sha256': sha256(marker)}
        raise RuntimeError('worker075 deliberate cleanup failure')
except RuntimeError as exc:
    negative.update(exception=str(exc), directory_removed=not folder.exists(),
                    output_removed=not marker.exists())

historical_present = [x for x in old_inventory['outputs'] if Path(x['path']).exists()]
study_inventory = inventory(STUDY)
stage_after = inventory(STAGE)
result = {
    'worker': '075', 'status': 'complete', 'question': 'Audio workspace cleanup and scalar hash retention audit',
    'command': '/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/075/audit.py',
    'toolchain': toolchain(),
    'source_hashes': {str(p.relative_to(ROOT)): sha256(p) for p in [Path(__file__), receipt_path, cleanup_path, old_inventory_path]},
    'historical_cleanup': {'receipt': str(cleanup_path), 'inventory_hash_matches': sha256(old_inventory_path) == cleanup['inventory_sha256'],
                           'scalar_receipt_hash_matches': sha256(receipt_path) == cleanup['scalar_archive_receipt_sha256'],
                           'historical_count': cleanup['deleted_count'], 'historical_logical_bytes': cleanup['deleted_logical_bytes'],
                           'inventory_entries': len(old_inventory['outputs']), 'referenced_outputs_present_now': len(historical_present),
                           'referenced_outputs_unavailable_now': len(old_inventory['outputs']) - len(historical_present)},
    'scalar_archives': {'receipt_entries': len(receipt['entries']), 'currently_present': sum((ROOT/e['archive']).is_file() for e in receipt['entries']),
                        'sample': samples},
    'failure_cleanup_negative_control': negative,
    'round4_study_inventory_snapshot': study_inventory,
    'owned_stage_before': before, 'owned_stage_after': stage_after,
    'generated_audio_retained_bytes': 0,
    'limits': ['Only four selected scalar archives decompressed and parsed; other archives checked for existence only.',
               'Output hashes are retained historical provenance; unavailable output bytes were not reconstructed or reverified.',
               'Current study inventory is a concurrent snapshot and excludes other workers temporary trees; it cannot prove global disk absence.',
               'No DSP render, music, CPU measurement, hardware, listening, production, shared API or dependency pin changes.'],
    'execution_history': ['Initial invocation failed before data processing: repository ROOT used parents[3], resolving experiments/experiments; corrected to parents[4]. No outputs or audio were produced by failed invocation.'],
    'failures': [], 'jobs_remaining': 0}
for s in samples:
    if not (s['archive_hash_matches'] and s['decompressed_hash_matches'] and s['parsed_records'] == s['expected_records'] and s['decoded_workspace_removed']):
        result['failures'].append(s['archive'])
if not negative['directory_removed'] or not negative['output_removed']:
    result['failures'].append('failure cleanup')
if stage_after['files']:
    result['failures'].append('owned stage not empty')
(OUT / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'sample_records': sum(x['parsed_records'] for x in samples), 'failures': result['failures'],
                  'historical': result['historical_cleanup'], 'stage_after': stage_after}, indent=2))
