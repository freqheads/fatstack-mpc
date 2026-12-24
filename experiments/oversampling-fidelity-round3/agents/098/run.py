#!/usr/bin/env python3
"""Bounded read-only non-repetition audit; writes only this worker directory."""
import collections, datetime, difflib, hashlib, json, pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
P=HERE.parent.parent
consumed={}
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(rel):
 p=P/rel; consumed[str(p)]=sha(p); return json.loads(p.read_text())
def put(name,x): (HERE/name).write_text(json.dumps(x,indent=2,default=str)+'\n')
def validate(tasks):
 ids=[t['worker_id'] for t in tasks]
 return len(ids)==100 and len(set(ids))==100 and set(ids)=={f'{i:03}' for i in range(1,101)} and all(t.get('prior_failure_or_limit','').strip() and t.get('new_mechanism_or_evidence','').strip() for t in tasks)
def duplicates(rows, key):
 groups=collections.defaultdict(list)
 for r in rows:groups[re.sub(r'\s+',' ',str(r[key]).strip()).casefold()].append(r['worker_id'])
 return [v for v in groups.values() if len(v)>1]
tasks=read('tasks.json')['tasks']; resources=read('resources.json');launch=read('agents/100/launches.json')['launches'];root=read('launches.json')['launches'];plan=read('coordinator/final-measurement-plan.json')
# Primary categories are human judgments about work products, not automated novelty verdicts.
prep={4,76,90,91,93}; audits={1,2,14,17,19,20,23,28,30,31,32,35,41,49,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,77,78,79,80,81,82,83,84,85,86,87,88,89,92,94,95,96,97,98,99}
rows=[]; table=(P/'agents/100/WORKERS.md').read_text();consumed[str(P/'agents/100/WORKERS.md')]=sha(P/'agents/100/WORKERS.md')
la={r['worker_id']:r for r in launch}
for t in tasks:
 i=t['worker_id'];n=int(i);f=P/f'agents/{i}/result.json'
 # Do not consume this worker's previous output or promote in-flight holdout results.
 d=read(f'agents/{i}/result.json') if f.exists() and i not in ('097','098','099','100') else {}
 category='coordination_acceptance' if n==100 else 'preparation_or_baseline' if n in prep else 'replication_falsification_or_audit' if n in audits else 'changed_mechanism_experiment'
 rows.append(dict(worker_id=i,family=t['family'],classification=category,question=t['question'],prior_failure_or_limit=t['prior_failure_or_limit'],changed_mechanism_or_evidence=t['new_mechanism_or_evidence'],actual_agent=la.get(i,root[0] if i=='100' else {}).get('canonical_agent_name'),launch_status=la.get(i,root[0] if i=='100' else {}).get('status','not_launched_at_snapshot'),reported_kind=d.get('kind'),reported_status=d.get('status','pending_at_snapshot'),reported_conclusion=d.get('conclusion'),failure_fields_present=[k for k in d if 'fail' in k.lower()],report=str(f.relative_to(P)) if d else None,report_sha256=sha(f) if d else None))
put('task-map.json',rows)
reports={}
for rel in ['agents/050/result.json','coordinator/results/balanced.json','coordinator/results/sparse-contiguous.json','coordinator/results/balanced-contiguous.json','coordinator/results/post-gain.json','coordinator/results/interim2-cpu.json']:
 d=read(rel);reports[rel]={'sha256':consumed[str(P/rel)],'status':d.get('status'),'summary':d.get('summary'),'limits':d.get('limits',d.get('limitations'))}
 if rel.endswith('post-gain.json'): reports[rel]['candidate_summaries']={k:v['summary'] for k,v in d['candidates'].items()}
 if rel.endswith('sparse-contiguous.json'):
  cases=d['cases']; reports[rel]['case_count']=len(cases)
  reports[rel]['case_keys']=list(cases[0]) if cases else []
source_records=[]; stages={}
for key in ['hermite','balanced','sparse050','contiguous','balanced_contiguous','post_balanced','post_contiguous']:
 r=resources['round3_candidates'][key];stage=pathlib.Path(r.get('shared_stage',r['adaptive'])).parent if 'shared_stage' in r else pathlib.Path(r['adaptive']).parent
 # shared_stage is stage/dsp-lab; parent is correct stage.
 stages[key]=stage; files={}
 for p in sorted((stage/'src').glob('*')):
  if p.is_file():files[str(p)]=sha(p)
 shared=pathlib.Path(r.get('shared_stage',stage/'dsp-lab'))/'src/dsp_lab/include/dsp_lab'
 for p in sorted(shared.rglob('*.hpp')) if shared.exists() else []:files[str(p)]=sha(p)
 binaries={v:sha(v) for k,v in r.items() if k in ('adaptive','fixed','default') and pathlib.Path(v).is_file()}
 source_records.append({'candidate':key,'stage':str(stage),'mechanism_file_hashes':files,'binary_hashes':binaries,'fingerprint':hashlib.sha256(json.dumps({str(pathlib.Path(k).relative_to(stage)):v for k,v in files.items()},sort_keys=True).encode()).hexdigest()})
put('sources.json',source_records)
deltas=[]
for child,parent in [('post_balanced','balanced'),('post_contiguous','balanced_contiguous'),('contiguous','sparse050'),('balanced_contiguous','balanced')]:
 changes=[]
 for name in ['Fatstack.cpp','LimiterIsland.h']:
  a=stages[parent]/'src'/name;b=stages[child]/'src'/name
  if a.exists() and b.exists():
   diff=list(difflib.unified_diff(a.read_text().splitlines(),b.read_text().splitlines(),fromfile=str(a),tofile=str(b)))
   changes.append({'file':name,'changed':sha(a)!=sha(b),'diff_lines':len(diff),'diff':diff if len(diff)<100 else diff[:45]+['[remaining diff retained by source hashes]']})
 deltas.append({'parent':parent,'child':child,'changes':changes})
put('source-deltas.json',deltas)
base_ok=validate(tasks); missing=[dict(t) for t in tasks];missing[0]['new_mechanism_or_evidence']='';dupe=[dict(t) for t in tasks];dupe[-1]['worker_id']=dupe[0]['worker_id']
fp=[r['fingerprint'] for r in source_records];injected=fp+[fp[-1]]
negative={'valid_manifest_accepted':base_ok,'removed_change_explanation_rejected':not validate(missing),'duplicated_worker_id_rejected':not validate(dupe),'same_source_relabel_detected':len(set(injected))<len(injected),'limits':'These structural controls catch missing mappings and exact relabels; they cannot prove algorithmic novelty or quality.'}
assert all(v for k,v in negative.items() if k!='limits')
put('negative-controls.json',negative)
findings=[
 {'topic':'counting','finding':'100 frozen questions include implementations, falsifications, replications, audits and preparation. Target is99 actual children plus coordinator100; root excluded. This snapshot is incomplete; no100-completed claim.'},
 {'topic':'repeated_settings','finding':'Repeated original workloads, controls, blocks and coefficients are preservation controls.019 explicitly reuses008 taps;023 finds sample-clocked policy already present in022/034/033. Neither is a new filter/controller algorithm. Distinct audit evidence is legitimate.'},
 {'topic':'root_performance_controls_retired','finding':'Earlier Hermite/guardband, symmetric/NEON/trusted/mono/planned and uncorrected sparse/BALANCED cost results are historical controls, not recovered wins. Final plan limits full matrix to post_balanced/post_contiguous. Existing losses remain; copied performance values cannot qualify new source hashes.'},
 {'topic':'sparse_chain','finding':'036 same-factor residual differs from rejected earlier plain delayed-input subtraction;042 stage integration had large release errors;043 repairs admission/drain but retains exact failures;044 full wrapper and050 batched G/circular history are further mechanism changes, not exact-preserving results. Contiguous changes scatter/history layout and is reported word-exact to050, so its96 repeated outputs are implementation verification, not96 independent quality wins.'},
 {'topic':'balanced_composition','finding':'BALANCED combines008/Hermite/033/045/048 with original CMSIS down/eager stereo. BALANCED-contiguous composes its controller with sparse path.64 engineering screens/33 causal prefixes each qualify bounded composition only; repeated cohorts overlap.'},
 {'topic':'post_gain','finding':'Source deltas and087 show actual real-FIR post-gain metadata repair in both post_* trees; distinct changed mechanism exists beyond Hermite. Each retains40/40 partition failures at44.1k and0/40 at48k; no global scheduling repair claim.'},
 {'topic':'unsupported_progress','finding':'No total-CPU-close1x, consistent fidelity-over1x, hardware, listening, universal exactness or production promotion follows from task counts, matched old8 screens, compilation, scalar MAC counts or isolated coefficients. Final timing and097 frozen holdout remain pending.'},
 {'topic':'source_identity','finding':'Source fingerprints bind available private files now, not proof of historical compiler dependency closure;094 historical provenance gaps remain. Different fingerprints establish changed text, not automatically changed mechanism or acceptance.'},
 {'topic':'worker_table','finding':'WORKERS table is a live summary and lags launch receipts (096 marked pending;097/098 not launched there at snapshot). Tool-returned launch log is actual identity evidence. Do not interpret stale table as failed launch or fabricate099.'}
]
counts=collections.Counter(r['classification'] for r in rows)
result={'worker_id':'098','question':next(t['question'] for t in tasks if t['worker_id']=='098'),'kind':'manifest_source_result_nonrepetition_audit','status':'completed_bounded_snapshot_remaining_workers_pending','method':'Read all100 frozen failure/change mappings, all currently completed001..096 result records, actual launches/table, final plan, selected final source/binary identities and direct parent/child source deltas. No numerical renders, builds or clocks. Primary work-product classifications are human judgments, not novelty scores.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/098/run.py'],'snapshot_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scalar_metrics':{'frozen_tasks':len(tasks),'tasks_with_failure_and_changed_evidence':sum(bool(t.get('prior_failure_or_limit')) and bool(t.get('new_mechanism_or_evidence')) for t in tasks),'classification_counts':dict(counts),'actual_child_launches':len(launch),'distinct_child_names':len(set(r['canonical_agent_name'] for r in launch)),'completed_child_receipts':sum(r['status']=='completed' for r in launch),'running_child_receipts':sum(r['status']=='running' for r in launch),'coordinator_actual_launches':len(root),'target_actual_agents_excluding_root':100,'actual_agents_launched_excluding_root_at_snapshot':len(launch)+len(root),'completed_result_records_consumed':sum(r['report'] is not None for r in rows),'exact_duplicate_questions':duplicates(tasks,'question'),'exact_duplicate_change_descriptions':duplicates(tasks,'new_mechanism_or_evidence'),'selected_source_trees':len(source_records),'distinct_source_fingerprints':len(set(fp))},'findings':findings,'selected_report_evidence':reports,'negative_controls':negative,'full_failures':[{'gate':'campaign_complete','status':'pending','detail':'097 locked holdout running;099 not launched at snapshot;100 final acceptance/timings pending. No waiting or majority vote.'},{'gate':'retained_partition','detail':'Each post_* has40/40 failing44.1k partition witnesses.48k repair does not erase them.'},{'gate':'novel_algorithm_count','detail':'Claim of100 independent algorithms or100 quality successes rejected; user requested100 agents.'},{'gate':'historical_source_closure','detail':'Fresh source hashes do not retroactively close every historical SDK/system dependency.'}],'conclusion':'Forward movement is documented through changed objectives, causal scheduling, sparse admission/history layout and real-FIR post-gain metadata; repeated tests are correctly useful replications/audits when labeled. There is no evidence here that counts or unchanged controls establish the product objective. Retain final qualification as pending.','limitations':['Snapshot during active097 and before099/100 completion; do not treat this as final accounting.','Structural duplicate checks only catch exact normalized text and exact source relabels; semantic duplicates assessed on mapped mechanisms and selected source deltas, not exhaustive theorem of novelty.','No timing, audio render, hardware, listening, production or Git actions.','No new reusable DSP mechanism or framework was introduced; no private DSP Lab proposal is needed for this bounded record audit.'],'hashes':{'inputs':consumed,'runnable':{str(HERE/'run.py'):sha(HERE/'run.py')},'source_binary_shared_dependency_manifest':str(HERE/'sources.json')},'artifacts':{'runnable':str(HERE/'run.py'),'task_map':str(HERE/'task-map.json'),'sources':str(HERE/'sources.json'),'source_deltas':str(HERE/'source-deltas.json')}}
put('result.json',result)
put('hashes.json',{str(p):sha(p) for p in HERE.iterdir() if p.is_file() and p.name!='hashes.json'})
print(json.dumps(result['scalar_metrics'],indent=2))
