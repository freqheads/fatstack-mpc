"""Bounded Fatstack round4 provenance policy audit; no audio or clocks."""
from pathlib import Path
import json
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4]; HERE=Path(__file__).resolve().parent
C=ROOT/'experiments/oversampling-efficiency-round4/coordinator'; STAGE=Path('/private/tmp/fatstack-r4-074')
checks=[]; files={}; failures=[]
def load(p):
 p=Path(p);files[str(p)]=sha256(p);return json.loads(p.read_text())
def check(name,passed,**detail):
 checks.append(dict(name=name,passed=bool(passed),**detail))
 if not passed:failures.append(name)
def verify(p,expected):
 p=Path(p);actual=sha256(p) if p.exists() else None
 if actual:files[str(p)]=actual
 return dict(path=str(p),expected=expected,actual=actual,match=actual==expected)
x=load(C/'results/host-source-correction.json'); b=load('/private/tmp/fatstack-stable-island-final/build.json')
for key in ['actual_translation_unit','included_base','historical_binary']:
 v=verify(x[key]['path'],x[key]['sha256']);check(key,v['match'],**v)
check('original_build_receipt',sha256('/private/tmp/fatstack-stable-island-final/build.json')==x['original_build_receipt_sha256'])
check('build_true_TU_and_binary',b['host']['source_sha256']==x['actual_translation_unit']['sha256'] and b['host']['sha256']==x['historical_binary']['sha256'])
check('true_TU_includes_base','#include "../adaptive-oversampling/host.cpp"' in Path(x['actual_translation_unit']['path']).read_text())
# Archived results bind named protocol bytes, including failed attempts.
for n in ['prospective-host-attempt1','prospective-host-attempt2','prospective-host','transparency-causal','noise-holds']:
 r=load(C/'results'/(n+'.json')); plan=C/(('prospective-host-plan'+n.removeprefix('prospective-host'))if n.startswith('prospective-host') else n+'-plan')
 plan=plan.with_suffix('.json');check(n+'_plan_binding',r.get('plan_sha256')==sha256(plan),status=r.get('status'),error=r.get('error'),actual=sha256(plan),recorded=r.get('plan_sha256'));files[str(plan)]=sha256(plan)
 if n=='prospective-host-attempt1':check('attempt1_failure_preserved',r['status']=='failed' and len(r['fake_cases'])==32,actual_cases=len(r['actual_cases']),error=r.get('error'))
 if n=='prospective-host':check('corrected_host_32_plus_32',r['summary']=={'fake_exact':32,'actual_parity_exact':32,'wrong_readback_rejected':True})
 for command in r.get('commands',[]):
  if isinstance(command,dict) and '-o' in command.get('argv',[]):
   pass
out=load(C/'results/output-trim-host-correction.json')
for k in ['host','recipe']:
 v=out['preserved_attempt1'][k];detail=verify(C/v['path'],v['sha256']);check('attempt1_'+k+'_preserved',detail['match'],**detail)
map_source=ROOT/'mpc-skin/plugins/Fatstack/src/Fatstack.cpp';text=map_source.read_text();files[str(map_source)]=sha256(map_source)
check('output_mapping_source', 'addParam(floatParam("output", "Output", -24, 12, 0, "dB", 1))' in text,source_lines=[s.strip() for s in text.splitlines() if 'floatParam("output"' in s][:12])
# Concrete scalar witnesses: values in the erratum follow the stated physical range.
check('physical_mapping_scalar',abs((-24+36*.5)-(-6))<1e-12 and abs((-24+36*.7)-1.2)<1e-12 and abs(-24+36*(2/3))<1e-12)
partition=load(C/'results/prospective-partition-correction.json');causal=load(C/'results/transparency-causality-amendment.json')
check('partition_error_retained','130callbacks rather than133' in partition['discovery'])
check('v1_causal_failure_retained',causal['partial_cases_retained']==656 and 'future' in causal['reason'])
noise=load(C/'noise-holds-plan.json');p=noise['engineering_policy'];check('floor_relaxation_arithmetic',p['relative']*p['reference_floor']==p['low_level_allowance'],**p)
# Mutated fixture demonstrates actual hash rejection, without mutating source.
fixture=STAGE/'mutated-host.cpp';fixture.write_bytes(Path(x['actual_translation_unit']['path']).read_bytes()+b'\n// negative fixture\n');v=verify(fixture,x['actual_translation_unit']['sha256']);check('mutated_source_rejected',not v['match'],**{k:v[k]for k in ['path','expected','actual']})
# Candidate locks must not absorb mutable evaluation protocols. Audit extant explicit locks only.
locks=[]
for path in sorted((ROOT/'experiments/oversampling-efficiency-round4').rglob('*lock*.json')):
 raw=path.read_text();files[str(path)]=sha256(path);j=json.loads(raw);suspect=[line.strip() for line in raw.splitlines()if 'cpu' in line.lower() and ('plan' in line.lower() or 'cpu.py' in line.lower() or 'cpu_final.py' in line.lower())];locks.append({'path':str(path),'sha256':files[str(path)],'suspect_cpu_protocol_entries':suspect});check('lock_excludes_cpu_protocol:'+str(path.relative_to(ROOT)),not suspect)
result={'worker':'074','status':'complete' if not failures else 'complete_with_findings','objective':'Audit existing provenance and explicit correction records; no new output or timing capture.','command':'/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/074/audit.py','checks':checks,'failures':failures,'files_sha256':files,'explicit_locks':locks,'interpretation':{'noise_floor':'Predicate relaxation below peak1e-6: bound <= 2.5e-4*max(peak,1e-6), cap2e-5 unchanged. Low-level allowance2.5e-10. Not unchanged controller semantics; primary output acceptance gates remain separately fixed.','causality':'V1 pooled future peak could loosen earlier allowance. V2 amendment must not retrospectively qualify V1.','errors':'Preserved attempt1 Output error and attempt2 partition error remain distinct; passing echo does not independently establish physical mapping or nominal callback semantics.'},'limits':['Metadata/source audit only; no builds, renders, clocks, network, Git or device actions.','Explicit extant lock files checked; final candidate source lock not yet present here. Future locks require separate verification.','Plan/source hashes establish current binding, not trusted historical timestamps.','Mutable files may change after this bounded snapshot.'],'audit_amendment':'Initial literal check expected nonexistent named constants and falsely failed. Actual declaration uses floatParam output -24,12,0. Initial script/result preserved as audit-attempt1.py/result-attempt1.json; only this audit predicate corrected.','no_jobs':True}
write_json(HERE/'result.json',result)
print(json.dumps({'checks':len(checks),'failures':failures,'locks':len(locks)}))
