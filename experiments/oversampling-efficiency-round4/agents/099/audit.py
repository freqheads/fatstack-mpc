"""Round4-specific accounting audit; no audio, timing or generic harness."""
import json, hashlib, collections, copy
from pathlib import Path
P=Path(__file__).resolve().parents[2]
O=Path(__file__).resolve().parent
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
tasks=read(P/'tasks.json'); launches=read(P/'agents/100/launches.json')
index=read(P/'agents/100/source-hash-index.json')
def names_errors(rows):
    errors=[]
    ids=[r['id'] for r in rows]; names=[r.get('canonical_name') for r in rows]
    if len(set(ids))!=len(ids): errors.append('duplicate_id')
    if len(set(names))!=len(names): errors.append('duplicate_name')
    for r in rows:
        if r.get('canonical_name') != '/root/r4_swarm_coordinator/r4_new_worker_'+r['id']:
            errors.append('missing_or_wrong_name:'+r['id'])
    if set(ids)!={f'{i:03d}' for i in range(1,100)}: errors.append('missing_or_extra_id')
    return errors
def hash_errors(entries):
    errors=[]
    for r in entries:
        p=P/r['path']
        if not p.is_file(): errors.append({'path':r['path'],'error':'missing'})
        elif sha(p)!=r['sha256']: errors.append({'path':r['path'],'error':'hash_mismatch'})
    return errors
finished=[r for r in launches if r['status']=='finished']
result_errors=[]
for r in finished:
    p=P/r['result_path']
    if not p.is_file() or sha(p)!=r.get('result_sha256'):result_errors.append(r['id'])
events=[]
for r in launches:
    events.append((r['launched_utc'],1,r['id']))
    if r.get('finished_utc'):events.append((r['finished_utc'],-1,r['id']))
active=peak=0; invalid=[]
for utc,delta,i in sorted(events):
    active+=delta;peak=max(peak,active)
    if active<0:invalid.append(i)
# Negative controls mutate memory only.
dup=copy.deepcopy(launches);dup[-1]['canonical_name']=dup[0]['canonical_name']
missing=copy.deepcopy(launches);del missing[-1]['canonical_name']
wronghash=copy.deepcopy(index['files'][:1]);wronghash[0]['sha256']='0'*64
quiet={n:read(P/'agents/100'/n) for n in ['interim-quiet.json','second-quiet.json','quiet-resume.json']}
# Retain exact source snapshot hashes, because coordinator accounting is live.
inputs=['tasks.json','agents/100/launches.json','agents/100/source-hash-index.json','agents/100/accounting.json','agents/100/TASK-FREEZE.json','agents/100/interim-quiet.json','agents/100/second-quiet.json','agents/100/quiet-resume.json','agents/100/checkpoint-amendments.jsonl','agents/100/launch-attempt-failures.json','agents/100/interpretation-notes.json','agents/055/result.json','agents/083/development-iteration.json','agents/083/README.md','agents/090/result.json']
for name in ['launches.json','source-hash-index.json','accounting.json']:
    (O/('observed-'+name)).write_bytes((P/'agents/100'/name).read_bytes())
findings=hash_errors(index['files'])
result={'worker':'099','status':'bounded_independent_audit_complete','commands':['python3 experiments/oversampling-efficiency-round4/agents/099/audit.py'],'counts':{'frozen_tasks':len(tasks['tasks']),'frozen_kinds':dict(collections.Counter(t['kind'] for t in tasks['tasks'])),'successful_child_receipts':len(launches),'unique_child_ids':len({r['id'] for r in launches}),'unique_canonical_names':len({r['canonical_name'] for r in launches}),'finished_child_receipts':len(finished),'running_child_receipts':[r['id'] for r in launches if r['status']!='finished'],'worker100_coordinator':'/root/r4_swarm_coordinator','maximum_receipt_interval_children':peak,'open_receipt_intervals':active,'indexed_files':len(index['files']),'indexed_missing_or_changed':len(findings),'finished_result_hash_failures':len(result_errors)},'manifest':{'task_ids_exact': [t['id'] for t in tasks['tasks']]==[f'{i:03d}' for i in range(1,101)],'freeze_hash_matches':sha(P/'tasks.json')==read(P/'agents/100/TASK-FREEZE.json')['sha256'],'name_errors':names_errors(launches),'receipt_interval_errors':invalid},'hash_findings':findings,'result_hash_errors':result_errors,'negative_controls':{'duplicate_name_rejected':bool(names_errors(dup)),'missing_name_rejected':bool(names_errors(missing)),'missing_id_rejected':bool(names_errors(launches[:-1])),'wrong_hash_rejected':bool(hash_errors(wronghash)),'missing_file_rejected':bool(hash_errors([{'path':'agents/099/deliberately-absent','sha256':'0'*64}]))},'quiet_records':quiet,'failed_spawn':read(P/'agents/100/launch-attempt-failures.json'),'exceptions':{'001':'Frozen implementation assignment is baseline preparation; not a new mechanism.','011':'Existing exchangeDelay API composition; not a new generic kernel.','055':'Novelty failure: already implemented by006/root; retain current-only shortcut falsification, do not count as new optimization.','083':'Initial development plan/result overwritten; development-iteration.json discloses unavailable original hashes. Retained final records do not recover original provenance.','090':'No separately persisted precompile/prerun plan; post-run LOCK is observed provenance only.'},'interpretation':['58 frozen implementation assignments are not58 novel or integrated mechanisms. No independent vote or parameter-variant count is warranted.','Receipt-recording UTC intervals support maximum2 recorded children; not guaranteed tool-start timestamps or OS-level concurrency proof.','First12 and second20 quiet records retained; first explicit RESUME retained. No separately named second RESUME receipt was found in worker100 directory; second-interim plan exists, which alone does not prove RESUME.','99 successful distinct child receipts plus actual coordinator identify100 launched agents excluding root; only98 child FINAL receipts exist at snapshot. Worker099 FINAL and worker100 acceptance still required before100complete.','Artifact hashes check surviving indexed bytes only, not validation outcomes, missing historical outputs, CPU success, hardware or listening.'], 'input_sha256':{n:sha(P/n) for n in inputs},'own_source_sha256':{'PLAN.json':sha(O/'PLAN.json'),'audit.py':sha(Path(__file__))},'jobs_remaining':False,'limits':['Light parser/hash audit only; no build/render/clock/network/Git/device actions.','Coordinator index is a pre099 snapshot and requires refresh after this FINAL and worker100 acceptance.','No independent proof that all retained artifacts are scientifically valid or all assigned implementations novel.']}
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'counts':result['counts'],'manifest':result['manifest'],'negative_controls':result['negative_controls'],'hash_findings':findings},indent=2))
