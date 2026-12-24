"""Fatstack-specific worker accounting; shared hashing/atomic JSON via DSP Lab."""
from pathlib import Path
import json
from datetime import datetime, timezone
from dsp_lab.provenance import sha256, write_json
BASE = Path(__file__).resolve().parents[2]
OWN = BASE / 'agents' / '100'

def main():
    tasks = json.loads((BASE / 'tasks.json').read_text())['tasks']
    root = json.loads((BASE / 'launches.json').read_text())['launches'] if (BASE / 'launches.json').exists() else []
    children = json.loads((OWN / 'launches.json').read_text())['launches']
    names = {i['worker_id']: i['canonical_agent_name'] for i in root + children}
    names['100'] = '/root/r3_swarm_coordinator'
    rows = ['# All 100 actual work packages', '', 'Experiments, replications, audits and measurement preparation are not independent algorithms, votes or listening trials. Root is excluded from the count. Every child result retains its full limitations.', '', '| Worker | Family | Kind | Status | Actual agent | Record |', '| --- | --- | --- | --- | --- | --- |']
    results = {}
    for t in tasks:
        n = t['worker_id']
        p = BASE / 'agents' / n / 'result.json'
        x = json.loads(p.read_text()) if p.exists() else {}
        results[n] = {'family': t['family'], 'kind': x.get('kind', 'pending'), 'status': x.get('status', 'pending'), 'canonical_agent_name': names.get(n), 'result': str(p.relative_to(BASE)), 'result_sha256': sha256(p) if p.exists() else None}
        clean = lambda v: str(v).replace('|', '/').replace('\n', ' ')
        rows.append(f"| {n} | {clean(t['family'])} | {clean(results[n]['kind'])} | {clean(results[n]['status'])} | {names.get(n, 'NOT LAUNCHED')} | [result](../{n}/result.json) |")
    (OWN / 'WORKERS.md').write_text('\n'.join(rows) + '\n')
    index = {}
    allowed = {'.py', '.cpp', '.c', '.h', '.hpp', '.patch', '.md', '.json'}
    for p in sorted((BASE / 'agents').rglob('*')):
        if not p.is_file() or p.suffix not in allowed or p.parent == OWN:
            continue
        index[str(p.relative_to(BASE))] = {'sha256': sha256(p), 'bytes': p.stat().st_size}
    ids = [i['worker_id'] for i in children]
    canonical = [i['canonical_agent_name'] for i in children]
    expected = {f'{i:03}' for i in range(1, 100)}
    account = {'generated_utc': datetime.now(timezone.utc).isoformat(), 'expected_children': 99, 'actual_launches': len(children), 'unique_ids': len(set(ids)), 'unique_canonical_names': len(set(canonical)), 'missing_ids': sorted(expected - set(ids)), 'unexpected_ids': sorted(set(ids) - expected), 'completed_children': sum(i['status'] == 'completed' for i in children), 'all_result_files_present': all((BASE / 'agents' / n / 'result.json').exists() for n in ids), 'count_policy': 'worker100 + 99 distinct new children = 100 actual workers, excluding root; no descendants counted', 'workers': results}
    write_json(OWN / 'accounting.json', account)
    write_json(OWN / 'source-hash-index.json', {'scope': 'Retained worker source/API/patch/report files; binaries/audio stay local. Worker100 dynamic accounting files excluded to avoid circular hashes.', 'files': index})

if __name__ == '__main__':
    main()
