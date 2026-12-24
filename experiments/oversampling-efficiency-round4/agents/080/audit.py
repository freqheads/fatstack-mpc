"""Named round-four matrix census; no audio construction, render, or clock."""
from pathlib import Path
from itertools import product
import json
from dsp_lab import provenance
ROOT=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc')
R=ROOT/'experiments/oversampling-efficiency-round4'
HERE=R/'agents/080'
def read(p):return json.loads(p.read_text())
p=read(R/'agents/062/PLAN.json');v=read(R/'agents/062/result.json')
expected=set(product(p['cases'],p['rates'],p['callbacks'],p['ceilings']))
rows=list(product(p['cases'],p['rates'],p['callbacks'],p['ceilings']))
def valid(xs):return len(xs)==192 and len(set(xs))==192 and set(xs)==expected
assert valid(rows)
negative={
 'removed_tuple_rejected':not valid(rows[:-1]),
 'duplicate_replacing_removed_tuple_rejected':not valid(rows[:-1]+[rows[0]]),
 'extra_duplicate_rejected':not valid(rows+[rows[0]]),
 'changed_factor_rejected':not valid(rows[:-1]+[rows[-1][:-1]+(16,)]),
}
assert all(negative.values())
locks=[];hashes={}
for n in ['059','060','061','062']:
 lock=read(R/f'agents/{n}/LOCK.json');checks=[]
 for row in lock['files']:
  f=Path(row['path']);actual=provenance.sha256(f) if f.exists() else None
  checks.append(dict(path=str(f),expected=row['sha256'],actual=actual,match=actual==row['sha256']))
 result=read(R/f'agents/{n}/result.json')
 locks.append(dict(worker=n,frozen_utc=lock['frozen_utc'],result_completed_utc=result.get('completed_utc'),freeze_precedes_result=lock['frozen_utc']<result.get('completed_utc',''),checks=checks))
 for f in (R/f'agents/{n}').iterdir():
  if f.is_file():hashes[str(f.relative_to(ROOT))]=provenance.sha256(f)
inputs=[dict(case=x['case'],rate=x['rate'],input_sha256=x['input_sha256']) for x in v['input_cases']]
assert len(inputs)==12 and len({(x['case'],x['rate']) for x in inputs})==12
assert {(x['case'],x['rate']) for x in inputs}==set(product(p['cases'],p['rates']))
hostplan=R/'coordinator/prospective-host-plan.json';hp=read(hostplan)
hr=read(R/'coordinator/results/prospective-host.json')
hostchecks=[]
for name,digest in hp['source_hashes'].items():
 f=R/'coordinator'/name
 if name=='host.cpp':f=ROOT/'experiments/adaptive-oversampling/host.cpp'
 actual=provenance.sha256(f) if f.exists() else None
 hostchecks.append(dict(path=str(f),expected=digest,actual=actual,match=actual==digest))
assert provenance.sha256(hostplan)==hr['plan_sha256']
# Deliberately only census actual names; no fabricated final lock or wall-clock claim.
plans=[str(f.relative_to(ROOT)) for f in sorted((R/'coordinator').glob('**/*.json')) if 'plan' in f.name.lower() or 'lock' in f.name.lower()]
finals=[x for x in plans if 'final' in Path(x).name.lower()]
for f in [hostplan,R/'coordinator/results/prospective-host.json',R/'coordinator/prospective_host.cpp',R/'coordinator/qualify_prospective_host.py',R/'coordinator/results/prospective-partition-correction.json',R/'agents/100/PROSPECTIVE-INPUT-DEFINITIONS.json',R/'agents/100/PROSPECTIVE-INPUT-DEFINITIONS.sha256']:
 hashes[str(f.relative_to(ROOT))]=provenance.sha256(f)
previous=[]
for n in ['087','093','097']:
 f=ROOT/f'experiments/oversampling-fidelity-round3/agents/{n}/result.json'
 x=read(f);previous.append(dict(path=str(f.relative_to(ROOT)),sha256=provenance.sha256(f),status=x.get('status'),top_level_fields=list(x)))
failures=[]
for lock in locks:
 for c in lock['checks']:
  if not c['match']:failures.append(c)
for c in hostchecks:
 if not c['match']:failures.append(c)
out=dict(status='bounded_matrix_verified_final_execution_lock_missing',worker='080',command='/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/080/audit.py',base_cells=len(rows),unique_base_cells=len(set(rows)),maximum_finalists=p['maximum_final_candidates'],explicit_control=p['candidate_slots'][0],maximum_slots=len(p['candidate_slots']),maximum_records_per_policy_one_mode=192*3,maximum_records_two_policies_one_mode=192*3*2,arithmetic_policies=p['arithmetic_policies'],exact_modes_frozen=False,negative_controls=negative,input_hash_rows=inputs,unique_input_byte_hashes=len({x['input_sha256'] for x in inputs}),locks=locks,host_source_hash_checks=hostchecks,host_plan_result_hash_match=True,host_summary_recorded=hr['summary'],host_actual_parity_input=hp['actual_parity']['input'],source_hash_failures=failures,final_plan_or_lock_names_found=finals,coordinator_plan_census=plans,chronology=['Original prospective definition frozen2026-12-24T16:02:29.025343+00:00.','059 lock16:45:33 precedes its input result16:46:02.','060 amendment and lock16:47:32 precede input result16:48:01; missing scale/DC-polarity meaning was resolved before generation, not silently present in original.','061 lock16:47:44 precedes input result16:47:44.361555.','062 lock16:49:52 precedes independent input result16:49:53.','Root partition correction16:56:12 preserves attempt2 and identifies repeated-verifier error. Current host plan16:56:21 uses nominal-boundary/event union. Its retained result references the exact plan hash.','No final selected-candidate/control/mode lock found in coordinator plan census; no final-capture chronology established.'],previous_failure_records_read=previous,hashes=hashes,candidate_outputs_rendered=0,retained_audio=0,limits=['Freeze times are retained declarative records; hash matches establish byte consistency, not independently authenticated creation times.','Input locks are not final binary/mode/control locks. Root must freeze exact selected artifacts, explicit matched control, native modes, policies, input hashes, callbacks, factors and full tuple list before fresh candidate outputs.','1152 records is a bound for one mode and two policies only; additional modes require explicit multiplier and prospective lock.','No final matrix reduction after outputs is allowed. Tuple equality rejects even same-count duplicate/replacement.','12 case/rate identities contain fewer unique byte hashes because normalized-frequency recipes can coincide across rates; rates remain separate execution cells.','Existing busy_transients actual-host parity is explicitly a reused regression, never a fresh holdout. No new candidate outputs or holdout claims made.','No audio generated; no build, timing, network, Git, device, production/shared edit, fidelity or hardware claim.'])
provenance.write_json(HERE/'result.json',out)
print(json.dumps(dict(status=out['status'],base_cells=192,negative_controls=negative,hash_failures=len(failures),final_locks=len(finals),input_identities=len(inputs),unique_input_byte_hashes=out['unique_input_byte_hashes'])))
