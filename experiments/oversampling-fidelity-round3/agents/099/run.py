"""Bounded record audit only: no DSP execution, compilation, or timing."""
import copy
import datetime
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(name, obj):
    (HERE / name).write_text(json.dumps(obj, indent=2) + '\n')


consumed = {}


def read(name):
    p = ROOT / name
    raw = p.read_bytes()
    consumed[str(p)] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


tasks = read('tasks.json')
resources = read('resources.json')
for name in ['WORKER.md', 'agents/100/REVIEW_NOTES.md', 'agents/100/ACCEPTANCE.md']:
    p = ROOT / name
    consumed[str(p)] = digest(p)
reports = {n: read(f'agents/{n}/result.json') for n in
           ['069', '074', '081', '083', '084', '085', '086', '087', '093', '094', '095', '096', '098']}
plan = read('coordinator/final-measurement-plan.json')
post = read('coordinator/results/post-gain.json')
reference = read('coordinator/results/final-reference.json')
lock = read('agents/097/LOCK.json')
host = read('agents/097/HOST-LOCK.json')
execution = read('agents/097/EXECUTION.json')
progress = read('agents/097/progress.json')
holdout_final = read('agents/097/result.json') if (ROOT / 'agents/097/result.json').exists() else None

# Independently bind available final binary/source/header dependencies to both locks.
locked_files = dict(lock['file_sha256'])
locked_files.update(host['files'])
for c in lock['candidates']:
    locked_files[c['binary']] = c['binary_sha256']
identity = []
for path, expected in sorted(locked_files.items()):
    actual = digest(path) if Path(path).is_file() else None
    identity.append({'path': path, 'expected_sha256': expected,
                     'actual_sha256': actual, 'match': actual == expected})
lock_links = {
    'LOCK': execution['LOCK_sha256'] == consumed[str(ROOT / 'agents/097/LOCK.json')],
    'HOST_LOCK': execution['HOST_LOCK_sha256'] == consumed[str(ROOT / 'agents/097/HOST-LOCK.json')],
}

actual_controls = reports['074']['actual_current_candidate']
control_summary = {}
for alignment in ['raw', 'analytical96']:
    rows = [r for r in actual_controls if r['alignment'] == alignment and r['case'] != 'unmodified']
    control_summary[alignment] = {
        'controls': len(rows),
        'raw_error_looks_better': sum(r['full_error_ratio_to_unmodified'] < 1 for r in rows),
        'rejected_by_full_or_desired_error': sum(r['rejected_by_increased_full_or_desired_error'] for r in rows),
    }

matrix = [
 {'gate': 'fidelity_over_released1x', 'status': 'not_established',
  'evidence': 'Captured clipper projections provide bounded hot-input evidence; quiet route may equal 1x. Old8 or own-fixed equality alone is not quality-over1x.',
  'remaining': 'Qualified complete-chain reference including upstream compressor/control aliases, desired signal/passband/phase/alias/convergence checks, demanding and transient cohorts.'},
 {'gate': 'total_cpu_close1x', 'status': 'pending_root_serial_measurement',
  'evidence': 'Final plan has direct released1x and kernel-matched fixed1/2/4/8; no final CPU inference from prior topology or work counters.',
  'remaining': 'All children quiet, then current exact binary serial pairs/distributions including detector/history/transitions/copies; no approved numerical cutoff.'},
 {'gate': 'frozen_holdout', 'status': holdout_final['status'] if holdout_final else 'pending_running',
  'evidence': 'Eight candidates/24 libraries locked with supplemental host lock; explicit GO receipt binds both exact hashes.',
  'remaining': '097 final receipt and all original failures; same-fixed8 diagnostic cannot qualify fidelity.'},
 {'gate': 'callback_partition', 'status': 'known_failures_retained',
  'evidence': 'Each post_* derivative has 0/40 retained 48k failures and 40/40 retained 44.1k failures; 087 localizes earlier 48k post-gain pre-ringing mismatch.',
  'remaining': '44.1k startup/whole-chunk gate invariance unresolved; do not erase with 48k repair.'},
 {'gate': 'own_fixed_preservation', 'status': 'known_failures_retained',
  'evidence': '093: 88/112 pass; 24 fail sustained_quiet/replay_islands at 2/4/8x and 128/511. 28 selected1x are word exact.',
  'remaining': 'Engineering thresholds unchanged. Diagnose intended response versus controller error separately; passing other workloads cannot override failures.'},
 {'gate': 'legacy_state_factory_contract', 'status': 'bounded_pass_with_semantic_gaps',
  'evidence': '095: 73816 checks, 1536 orderings, 112 trim lineage checks; deterministic released words exact. Public effSetChunk accepts NaN Output, unknown ID, duplicate ID in all eight.',
  'remaining': 'No claim malformed states are semantically rejected. NaN output parameter observed; processing after load untested. Parameter-only restores cannot infer legacy identity.'},
 {'gate': 'latency', 'status': 'reported32_bounded_measured_limits',
  'evidence': '096: reports32 on every callback; 144 nonstartup dry tests and192 mix tests pass,48 startup dry hypotheses fail.',
  'remaining': 'Wet peak is not phase proof; 44.1k startup/partition prevents universal wet latency certification.'},
 {'gate': 'shared_package_provenance', 'status': 'bounded_pass_historical_gaps',
  'evidence': '081 reconstructs11 headers with ordered prerequisites;083 archive/installed checks plus missing-header controls;094 active dependency scans and16/16 mutations detected.',
  'remaining': 'Historical source-to-object/system/link/runtime closure incomplete; wheel prose docs absent; earlier vendor objects uninstrumented. Package proof is not hardware proof.'},
 {'gate': 'production_arithmetic_policy', 'status': 'not_numerically_qualified',
  'evidence': 'Study uses -ffp-contract=off -fno-fast-math. SDK default contraction is distinct.086 target links are compilation evidence.',
  'remaining': 'Complete consumer output qualification under actual production flags and target runtime; bounded085 equal-word cohort is not universal equivalence.'},
 {'gate': 'hardware_listening_promotion', 'status': 'not_qualified',
  'evidence': 'Native macOS study only; no new actual MPC execution or controlled listening evidence.',
  'remaining': 'Actual MPC total CPU/deadlines/stability and quality acceptance; no audibility threshold or deployment authorization inferred.'},
 {'gate': 'agent_accounting', 'status': 'audit_counts_not_algorithms',
  'evidence': '098 classifies35 changed experiments,59 replications/falsifications/audits,5 preparation/baselines,1 coordinator.',
  'remaining': '100 finalizes actual99 children plus coordinator completion; count never a majority vote or100 independent algorithms.'},
]

# Claim-level negative controls: explicit logical gates, not simulated DSP evidence.
def promotable(e):
    return (e.get('quality_over1x') is True and e.get('whole_chain_reference') is True
            and e.get('total_cpu_measured') is True and e.get('cpu_goal_accepted') is True
            and e.get('known_blockers_resolved') is True)

qualified = dict.fromkeys(['quality_over1x', 'whole_chain_reference', 'total_cpu_measured',
                          'cpu_goal_accepted', 'known_blockers_resolved'], True)
negative = []
for label, changes in [
 ('old8_equivalence_only', {'quality_over1x': False}),
 ('clipper_only_oracle', {'whole_chain_reference': False}),
 ('MAC_counts_or_old_topology_cpu', {'total_cpu_measured': False}),
 ('unapproved_near1x_cutoff', {'cpu_goal_accepted': False}),
 ('majority_passes_with_known_failures', {'known_blockers_resolved': False}),
]:
    e = copy.copy(qualified); e.update(changes)
    negative.append({'claim': label, 'rejected': not promotable(e)})
negative += [{'claim': 'qualified_hypothetical_positive_control', 'accepted': promotable(qualified)},
             {'claim': 'package_build_implies_hardware', 'rejected': matrix[9]['status'] == 'not_qualified'}]

failures = {'audit_identity_mismatches': [x for x in identity if not x['match']],
            'execution_lock_link_failures': [k for k,v in lock_links.items() if not v],
            'retained_source_failure_records': {},
            'promotion_matrix_unresolved': [x for x in matrix if x['status'] != 'pass']}
for n, report in reports.items():
    failures['retained_source_failure_records'][n] = {
        k: report[k] for k in ['full_failures', 'failures', 'semantic_findings'] if k in report}
write('fullfailures.json', failures)
write('evidence-matrix.json', matrix)
write('negative-controls.json', {'recorded074': control_summary, 'claim_controls': negative,
                              'limits': 'Claim predicates are audit logic, not new numerical tests.074 records independently re-counted, not rerendered.'})
write('lock-verification.json', {'links': lock_links, 'files': identity})
hashes = {'audit_source': {str(Path(__file__)): digest(__file__), str(HERE/'README.md'): digest(HERE/'README.md')}, 'consumed_records': consumed,
          'locked_source_binary_shared_dependency_hashes': identity,
          'output_files': {n: digest(HERE/n) for n in ['fullfailures.json','evidence-matrix.json','negative-controls.json','lock-verification.json']}}
write('hashes.json', hashes)
result = {
 'worker_id': '099',
 'question': 'Does actual evidence establish fidelity over1x and total CPU close1x before root timings?',
 'kind': 'independent_pre_timing_evidence_and_promotion_audit',
 'status': 'complete_bounded_audit_promotion_not_established',
 'snapshot_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'method': 'Read frozen task/resources/acceptance notes, actual reports and both097 locks. Recount074 controls; independently hash locked files and verify GO links. No rendering, builds, timings, network, devices, Git or production edits.',
 'commands': ['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/099/run.py'],
 'scalar_metrics': {'candidate_count': lock['candidate_count'], 'library_count': lock['library_count'],
                    'locked_files_checked': len(identity), 'identity_mismatches': sum(not x['match'] for x in identity),
                    'own_fixed093_failures': reports['093']['scalar_metrics']['failures'],
                    'semantic095_NaN_accepted': reports['095']['scalar_metrics']['accepted_NaN_output_states'],
                    'evidence_gates': len(matrix), 'final_cpu_measured_by099': False},
 'holdout_snapshot': {'final_receipt_present': holdout_final is not None, 'progress': progress,
                      'scope': 'Live partial snapshot only; coordinator must reread final097. Planned11640 total frozen records are not completed evidence.'},
 'source_binary_input_shared_dependency_hashes': 'hashes.json',
 'lock_drift_interpretation': 'One changed path is final-measurement-plan.json: its recorded10:10 supplemental093 timing amendment is later than097 source lock. No candidate binary/source/header drift observed. Preserve original locks and document plan amendment; current lock is not a claim every locked metadata file is unchanged.',
 'full_failures': 'fullfailures.json', 'negative_controls': 'negative-controls.json',
 'evidence_matrix': 'evidence-matrix.json',
 'conclusion': 'Do not promote. Both product objectives remain unestablished before final serial CPU; full-chain reference remains unqualified and known numerical/state/partition limits persist. Successful preservation, packaging and native builds are bounded engineering progress.',
 'limitations': ['No new DSP execution or timing; source report claims retained with hashes, not universally reproduced.',
                 '097 still active unless final_receipt_present; no waiting for rootCPU or final acceptance.',
                 'Source locks bind current files, not historical source-to-binary reproducibility.',
                 'No new reusable kernel or infrastructure; private DSP Lab staging not required for this record-only audit.',
                 'No CPU percentage, audibility inference, hardware, listening, release or deployment claim.'],
 'runnable_artifact_path': str(Path(__file__))}
write('result.json', result)
print(json.dumps({'status': result['status'], 'metrics': result['scalar_metrics'], 'holdout_final': holdout_final is not None}))
