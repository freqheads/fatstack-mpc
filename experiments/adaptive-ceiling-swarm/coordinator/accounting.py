"""Account for the 100 named Fatstack work packages without summing test cohorts."""
import argparse
from collections import Counter
import json
from pathlib import Path

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--allow-incomplete', action='store_true')
    args = parser.parse_args()
    tasks = json.loads((HERE/'tasks.json').read_text())['tasks']
    assert len(tasks) == 100
    assert {t['worker_id'] for t in tasks} == {f'{i:03}' for i in range(1, 101)}
    log_path = HERE/'agents/100/launches.json'
    log = json.loads(log_path.read_text())
    children = log['launches']
    assert len({r['worker_id'] for r in children}) == len(children)
    assert len({r['canonical_agent_name'] for r in children}) == len(children)
    expected_children = {f'{i:03}' for i in range(19, 100)} - {'050'}
    assert {r['worker_id'] for r in children} <= expected_children
    rows = []
    for task in tasks:
        worker_id = task['worker_id']
        result_path = HERE/f'agents/{worker_id}/result.json'
        result = json.loads(result_path.read_text()) if result_path.exists() else {}
        if result and 'worker_id' in result:
            assert str(result['worker_id']).zfill(3) == worker_id, result_path
        child = next((r for r in children if r['worker_id'] == worker_id), None)
        if child:
            launch_evidence = {'source': 'agents/100/launches.json', **child}
        elif worker_id == '100':
            launch_evidence = {'canonical_agent_name': '/root/swarm_100_coordinator',
                               'source': 'root collaboration tool transcript'}
        elif int(worker_id) <= 18 or worker_id == '050':
            launch_evidence = {
                'source': 'preceding root turn: actual launches retained in conversation checkpoint',
                'canonical_agent_name': None,
                'limit': 'Original canonical names were not copied into campaign files; not reconstructed.'}
        else:
            launch_evidence = None
        rows.append({**task, 'status': result.get('status', 'unclassified_report' if result else 'missing'),
            'kind': result.get('kind', 'unspecified'),
            'identity_in_result': 'worker_id' in result,
            'result': str(result_path.relative_to(HERE)) if result else None,
            'result_sha256': sha256(result_path) if result else None,
            'launch_evidence': launch_evidence})
    missing = [r['worker_id'] for r in rows if not r['result']]
    complete_log = ({r['worker_id'] for r in children} == expected_children
                    and all(r['status'] == 'completed' for r in children))
    if not args.allow_incomplete:
        assert not missing, missing
        assert complete_log, '80 actual child launches/completions required'
    record = {
        'scope': '100 actual worker assignments; no sum of overlapping tests or independent-algorithm claim',
        'baseline_commit': json.loads((HERE/'tasks.json').read_text())['baseline_commit'],
        'results_present': len(rows)-len(missing), 'missing': missing,
        'sub_swarm_launches': len(children),
        'sub_swarm_completed': sum(r['status'] == 'completed' for r in children),
        'sub_swarm_launch_accounting_complete': complete_log,
        'kind_counts': dict(Counter(r['kind'] for r in rows)),
        'status_counts': dict(Counter(r['status'] for r in rows)),
        'limits': ['Statuses are preserved worker descriptions, not standardized promotion verdicts.',
                   'First19 worker launch identities live in the earlier tool transcript; only IDs were preserved at checkpoint.',
                   'A report/patch/planned measurement is not a measured performance or listening pass.'],
        'workers': rows,
    }
    write_json(HERE/'accounting.json', record)
    lines = ['# Worker results', '',
             'These are distinct work packages. Counts do not represent independent algorithms,',
             'nonoverlapping test cases or listening trials. Statuses retain each worker’s wording.', '',
             '| Worker | Family | Question | Recorded status |', '| --- | --- | --- | --- |']
    for row in rows:
        label = f"[{row['worker_id']}]({row['result']})" if row['result'] else row['worker_id']
        lines.append(f"| {label} | {row['family']} | {row['question'].replace('|', '/')} | {row['status'].replace('|', '/')} |")
    (HERE/'WORKERS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k: record[k] for k in ('results_present', 'missing', 'sub_swarm_launches', 'sub_swarm_completed')}))


if __name__ == '__main__':
    main()
