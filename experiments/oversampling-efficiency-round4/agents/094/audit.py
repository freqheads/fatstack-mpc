"""Worker094: read-only policy-specific final-selection audit; never renders."""
from pathlib import Path
import json,itertools,datetime,copy
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; R=HERE.parents[1]; C=R/'coordinator'
STAGE=Path('/private/tmp/fatstack-r4-094');STAGE.mkdir(exist_ok=False)
def read(p):return json.loads(p.read_text())
def snap(p):return {'path':str(p),'sha256':sha256(p)}
def check(p,want):return {'path':str(p),'expected':want,'actual':sha256(p)if p.exists()else None,'match':p.exists()and sha256(p)==want}
def ready(x):
    # Deliberately fail closed; this synthetic contract is not a root lock.
    return bool(x.get('finalists') and len(x['finalists'])<=2 and x.get('explicit_corrected_control') and x.get('identities_complete') and x.get('exact_matrix') and x.get('frozen_before_outputs'))
defs=read(R/'agents/100/PROSPECTIVE-INPUT-DEFINITIONS.json')
cells=list(itertools.product([x['name']for x in defs['inputs']],defs['rates'],defs['callbacks'],defs['controls']['ceiling']))
locks=[];checks=[]
for worker in ['059','060','061','062']:
    p=R/'agents'/worker;lock=read(p/'LOCK.json');res=read(p/'result.json')
    locks.append({'worker':worker,'freeze':lock['frozen_utc'],'result':res['completed_utc'],'freeze_precedes_result':lock['frozen_utc']<=res['completed_utc']})
    for row in lock['files']:checks.append(check(Path(row['path']),row['sha256']))
plan=read(C/'noise-holds-plan.json'); nr=read(C/'results/noise-holds.json'); hp=read(C/'noise-handover-plan.json');hr=read(C/'results/noise-handover.json')
source_checks=[check(Path('/private/tmp/fatstack-r4-transparency-holds')/p,h)for p,h in plan['source_hashes'].items()]
binary_checks=[check(Path('/private/tmp/fatstack-r4-transparency-holds')/p,h)for p,h in nr['libraries'].items()]
census=[];finals=[]
for p in sorted(C.glob('*.json')):
    x=read(p);keys=list(x)
    census.append({'name':p.name,'sha256':sha256(p),'keys':keys})
    # Inspect both names and the actual selected/control/matrix fields.
    if any(k in x for k in ['finalists','selected_candidates','final_execution_lock','execution_matrix'])or('prospective'in p.name and ('final'in p.name or 'lock'in p.name)):finals.append(p.name)
identity=[]
for label in ['long','support']:
    src=Path('/private/tmp/fatstack-r4-transparency-holds')/label/'src/LimiterIsland.h'
    text=src.read_text()if src.exists()else ''
    identity.append({'candidate':label,'hold':'250ms'if label=='long'else'81consecutive','source_sha256':sha256(src)if src.exists()else None,'hold_predicate_present':('safeFrames>=std::uint64_t(sampleRate*.25)'if label=='long'else'safeFrames>=std::uint64_t(81)')in text,'binary_hashes':{k:v for k,v in nr['libraries'].items()if k.startswith(label+'/')}})
positive={'finalists':['long250ms','support81'],'explicit_corrected_control':True,'identities_complete':True,'exact_matrix':True,'frozen_before_outputs':True}
negative=copy.deepcopy(positive);negative.pop('explicit_corrected_control')
previous=[]
for name in ['087','093','097']:
 p=ROOT/'experiments/oversampling-fidelity-round3/agents'/name/'result.json';x=read(p);previous.append({**snap(p),'status':x['status']})
evidence={'input_lock_checks':checks,'source_checks':source_checks,'binary_checks':binary_checks,'coordinator_json_census':census,'candidate_identity':identity,'chronology':locks,'previous_failures':previous}
write_json(HERE/'evidence.json',evidence)
result={'worker':'094','status':'audit_complete_final_execution_not_ready','completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':'/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/094/audit.py','ready':False,'base_cells':len(cells),'unique_base_cells':len(set(cells)),'input_lock_hash_checks':len(checks),'input_lock_hash_failures':sum(not x['match']for x in checks),'candidate_source_checks':len(source_checks),'candidate_source_failures':sum(not x['match']for x in source_checks),'candidate_binary_checks':len(binary_checks),'candidate_binary_failures':sum(not x['match']for x in binary_checks),'all_input_freezes_precede_results':all(x['freeze_precedes_result']for x in locks),'noise_plan_result_hash_match':sha256(C/'noise-holds-plan.json')==nr['plan_sha256'],'handover_plan_result_hash_match':sha256(C/'noise-handover-plan.json')==hr['plan_sha256'],'regression_cases':len(nr['cases']),'regression_tail_cases':len(nr['tail_cases']),'handover_cases':len(hr['cases']),'noise_summary':nr['summary'],'handover_summary':hr['summary'],'max_finalists':2,'explicit_control_slots_required':1,'maximum_records_two_policies_one_mode':len(cells)*3*2,'final_execution_lock_candidates_found':finals,'negative_controls':{'synthetic_complete_contract_accepts':ready(positive),'missing_explicit_control_rejected':not ready(negative)},'gaps':['No root final selected-candidate/control/mode execution lock found; available input locks explicitly exclude future candidates.','Long250ms/support81 adaptive and fixed binary hashes exist for off/sdkdefault, but regression plans are not final prospective selection.','Root must freeze explicit same-policy corrected control artifacts, source/kernel identities, supported native modes and complete192-cell tuple list before fresh outputs.','No final-capture chronology established. Declarative freeze times and current hash equality are not authenticated creation-time proof.'],'candidate_outputs_rendered':0,'timings_run':0,'retained_audio_files':0,'no_jobs_remaining':True,'hashes':{str(p.relative_to(ROOT)):sha256(p)for p in [HERE/'PLAN.json',HERE/'audit.py',HERE/'evidence.json',R/'agents/080/result.json',C/'noise-holds-plan.json',C/'results/noise-holds.json',C/'noise-handover-plan.json',C/'results/noise-handover.json']},'limits':['Audits retained scalar records only; no fidelity, CPU, listening or hardware qualification.','Regression coverage does not constitute fresh holdout evidence; old 8kColor/44.1kstartup/passband failures remain.','Synthetic readiness contract is worker-local negative testing only, never an invented root lock.']}
write_json(HERE/'result.json',result)
print(json.dumps({k:result[k]for k in ['status','base_cells','input_lock_hash_checks','input_lock_hash_failures','candidate_source_checks','candidate_source_failures','candidate_binary_failures','final_execution_lock_candidates_found','negative_controls']}))
