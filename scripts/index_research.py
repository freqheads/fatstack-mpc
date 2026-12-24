#!/usr/bin/env python3
"""Index Fatstack-specific study records; never execute experiments or modify evidence."""
from pathlib import Path
import argparse
import collections
import csv
import hashlib
import io
import json

ROOT=Path(__file__).resolve().parents[1]

def render():
    source=json.loads((ROOT/'measurements/studies.json').read_text())
    studies=source['studies']
    assert len({s['id'] for s in studies})==len(studies)
    discovered={str(p.relative_to(ROOT)) for parent in ['measurements','experiments'] for p in (ROOT/parent).iterdir() if p.is_dir()}
    excluded={'measurements/documentation-history','measurements/releases','measurements/session-history','measurements/tooling'}
    assert discovered-excluded=={s['path'] for s in studies},'Add new campaigns to studies.json or declare their non-campaign role'
    records=[]
    lines=['# Experiment and measurement index','',
      'Read [the current sound summary](../docs/RESEARCH.md) first. This table is chronological research navigation, not a count of independent experiments. Historical status is preserved; later qualification supersedes older mismatch counts.','',
      '| Study | Outcome at that checkpoint | Important finding |','| --- | --- | --- |']
    for s in studies:
        report=ROOT/s['report']; assert report.is_file()
        files=sorted(p for p in (ROOT/s['path']).rglob('*') if p.is_file() and not p.is_symlink()
                     and '__pycache__' not in p.parts and p.suffix.lower() not in {'.pyc','.pyo'}
                     and p.name!='.DS_Store')
        row={**s,'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest(),
          'retained_file_count':len(files),'retained_bytes':sum(p.stat().st_size for p in files),
          'file_types':dict(sorted(collections.Counter(p.suffix.lower() or '(none)' for p in files).items())),
          'evidence_scope':'Retained report/files, excluding volatile Python caches and Finder metadata; capture availability and numerical correctness are not revalidated by this index.'}
        records.append(row)
        link=Path('..')/s['report'];lines.append(f"| [{s['id']}]({link.as_posix()}) | {s['status']} | {s['finding']} |")
    lines+=['','## Release records and evidence availability','',
      '[1.1 validation](releases/1.1.0/README.md) · [1.0 validation](releases/1.0.0/README.md) · [OpenMPC history](releases/openmpc/README.md) · [Documentation provenance](documentation-history/README.md) · [Local-only lifecycle-round recovery note](session-history/2026-12-17-lifecycle.md)','',
      'No recordings were rendered, rescored or listened to when generating this index. Catalog file sizes/counts describe retained checkout files, not capture coverage. Machine evidence keeps original paths and hashes. See [archive guidance](README.md) for missing-audio and overlapping-panel limits.','']
    csv_out=io.StringIO(newline='');w=csv.DictWriter(csv_out,fieldnames=['id','report','status','finding','successor','report_sha256','retained_file_count','retained_bytes'],lineterminator='\n');w.writeheader()
    for row in records:w.writerow({k:row[k] for k in w.fieldnames})
    return {'INDEX.md':'\n'.join(lines),'catalog.json':json.dumps({'schema_version':1,'campaigns':len(records),'studies':records},indent=2)+'\n','catalog.csv':csv_out.getvalue()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true',help='verify generated files are current without writing');args=parser.parse_args()
    for name,text in render().items():
        path=ROOT/'measurements'/name
        if args.check:assert path.read_bytes()==text.encode(),f'Stale index: {path}; run scripts/index_research.py'
        else:path.write_bytes(text.encode())
    print('PASS: study coverage, report links/hashes and generated catalogs'+(' verified' if args.check else ' updated'))

if __name__=='__main__':main()
