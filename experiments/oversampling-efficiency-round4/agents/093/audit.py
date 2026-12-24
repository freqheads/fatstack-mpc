"""FATSTACK-specific retained-evidence audit; no DSP execution or timing."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
R3 = ROOT / 'experiments/oversampling-fidelity-round3'
R4 = ROOT / 'experiments/oversampling-efficiency-round4'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_text())

assert sha(OUT / 'PLAN.json') == (OUT / 'PLAN.sha256').read_text().strip()
old_ids = ['009', '036', '037', '038', '042', '043', '046', '048', '049', '072']
old = {}
for n in old_ids:
    p = R3 / 'agents' / n / 'result.json'
    x = load(p)
    old[n] = {'path': str(p.relative_to(ROOT)), 'sha256': sha(p),
              'question': x['question'], 'conclusion': x.get('conclusion'),
              'recorded_artifact_hashes': x.get('hashes', {}),
              'first_failure': (x.get('full_failures') or x.get('failures') or [None])[0],
              'artifact_policy': 'Hashes copied from retained records; historical temporary artifacts not reverified.'}
    for key in ['scalar_metrics', 'summary', 'input_hash', 'input_hashes']:
        if key in x:
            old[n][key] = x[key]

cpu_path = R3 / 'coordinator/results/final-matrix-cpu.json'
cpu = load(cpu_path)
rows = []
for c in cpu['cases']:
    if c['ceiling'] == '8x' and c['baseline'] == 'released1x':
        stats = c['timing']['statistics']['cpu']
        # Reciprocal of paired median speedup is median paired candidate/reference cost.
        ratio = 1.0 / stats['speedup']['median']
        rows.append({k: c[k] for k in ['candidate', 'workload', 'block', 'ceiling', 'baseline', 'input_sha256']} | {'cpu_ratio_candidate_over_released1x': ratio, 'paired_count': c['timing']['pair_count']})
by = {(r['candidate'], r['workload'], r['block']): r for r in rows}
contradictions = []
for r in rows:
    if r['candidate'] != 'post_contiguous':
        continue
    b = by[('post_balanced', r['workload'], r['block'])]
    if r['cpu_ratio_candidate_over_released1x'] > b['cpu_ratio_candidate_over_released1x']:
        contradictions.append({'workload': r['workload'], 'block': r['block'], 'sparse_over_released': r['cpu_ratio_candidate_over_released1x'], 'cmsis_over_released': b['cpu_ratio_candidate_over_released1x'], 'ratio_of_separate_paired_medians_sparse_over_cmsis': r['cpu_ratio_candidate_over_released1x'] / b['cpu_ratio_candidate_over_released1x'], 'scope': 'Descriptive ratio of separately paired medians, not direct sparse/CMSIS paired capture.'})
assert contradictions

matrix = [
    ('009', 'Stereo source traversal/phase scheduling with unchanged CMSIS arithmetic', 'Sparse per-frame G65/event/history shifts (old049); independent from changed stereo traversal.', 'Half source visits is not half total CPU; needs complete-consumer paired timing.'),
    ('046', 'Multistage halfband FIR cascade, changed execution topology', 'Old009 asymmetric Remez filter failed response gates; current cascade has different stage allocation and kernels.', 'Five/six current response records fail; default contraction 779/3840 mismatches; no transparent promotion.'),
    ('048', 'Direct phase-scattered final-buffer stores', 'Old036/042/043 residual decomposition regrouped arithmetic; current048 retains accumulation and removes scratch traffic.', 'Scalar lane stores replace vector destination stores; store/read counts alone cannot establish speedup.'),
    ('049', 'Block-major/channel-minor CMSIS schedule with separate channel state', 'Old037/038 symmetric pre-add accumulation changes rounding; current049 preserves per-channel arithmetic and call sizes.', 'Still 12288 CMSIS calls in each schedule; fused-channel negative has two wrong right-channel words.')]
current = []
for n, mechanism, delta, gate in matrix:
    p = R4 / 'agents' / n / 'result.json'
    x = load(p)
    current.append({'worker': n, 'path': str(p.relative_to(ROOT)), 'sha256': sha(p), 'changed_mechanism': mechanism, 'delta_from_prior_failure': delta, 'remaining_gate': gate, 'status': x.get('status')})

# Deliberately false claim: a structural operation reduction alone establishes speedup.
def qualify_speedup(claim):
    return bool(claim.get('same_policy_complete_consumer') and claim.get('direct_paired_cpu_ratio') is not None and claim['direct_paired_cpu_ratio'] < 1)
negative = [
    {'claim': 'Half stereo source visits proves 2x speedup', 'source_visits_before': 194652, 'source_visits_after': 97326},
    {'claim': 'Eliminating 378560 scratch stores and reads proves speedup', 'removed_stores': 378560, 'removed_reads': 378560},
    {'claim': 'Sparse is universally faster than CMSIS', 'retained_counterexamples': len(contradictions)},
    {'claim': 'Symmetry/residual/ADAA unchanged retries can be promoted', 'prior_failures_retained': True}]
for n in negative:
    n['accepted'] = qualify_speedup(n)
    assert not n['accepted']
result = {'worker': '093', 'status': 'complete_retained_evidence_audit', 'plan_sha256': sha(OUT/'PLAN.json'),
          'commands': ['python3 experiments/oversampling-efficiency-round4/agents/093/audit.py'],
          'prior_witnesses': old, 'mechanism_delta_table': current,
          'cpu_source': {'path': str(cpu_path.relative_to(ROOT)), 'sha256': sha(cpu_path), 'rate': cpu['rate'], 'platform': cpu['platform'], 'policy': cpu['candidate_arithmetic_policy'], 'scope': 'Historical native Run.process, no subtraction; paired against release1x, not MPC utilization.'},
          'retained_cpu_rows': rows, 'sparse_slower_counterexamples': contradictions,
          'falsified_claim_negative_controls': negative,
          'limits': ['No new timing/build/audio or unchanged-failure reruns.', 'No source operation count implies CPU gain.', 'No numerical CPU/audibility acceptance cutoff approved.', 'Retained witness hashes establish record identity; missing temporary outputs not reconstructed.', 'No current full-consumer, target hardware, quality, latency or listening qualification.'],
          'no_jobs': True, 'audit_source_sha256': sha(Path(__file__))}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'old_witnesses': len(old), 'current_proposals': len(current), 'retained_cpu_rows': len(rows), 'sparse_slower_counterexamples': len(contradictions), 'false_claims_rejected': len(negative), 'no_jobs': True}))
