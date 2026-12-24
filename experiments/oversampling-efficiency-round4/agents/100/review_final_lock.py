"""Independent round-four final lock review; read-only evidence, no captures/clocks."""
from pathlib import Path
import json,datetime
from dsp_lab.provenance import sha256
study=Path(__file__).resolve().parents[2];root=study.parents[1];coord=study/'coordinator'
lockpath=coord/'final-source-lock.json';planpath=coord/'final-evaluation-plan.json'
lock=json.loads(lockpath.read_text());plan=json.loads(planpath.read_text());checks=[]
def check(path,want,label):
 path=Path(path);got=sha256(path) if path.is_file() else None
 checks.append(dict(label=label,path=str(path),expected=want,actual=got,pass_all=got==want))
def binary_records(value,label):
 if isinstance(value,dict):
  if 'path' in value and 'sha256' in value:check(value['path'],value['sha256'],label)
  for key,child in value.items():
   if isinstance(child,(dict,list)):binary_records(child,label+'/'+str(key))
 elif isinstance(value,list):
  for index,child in enumerate(value):binary_records(child,label+'/'+str(index))
for key in ['candidates','fixed_cpu_controls','fresh_control','release_anchor','hosts','transport']:binary_records(lock[key],key)
for key in ['source_header_hashes','vendor_objects']:
 for path,digest in lock[key].items():check(path,digest,key)
for path,digest in lock['evidence_hashes'].items():check(coord/path,digest,'evidence')
for name,worker in [('multitone_sparse_edges','059'),('biased_hf_polarity','060'),('automation_startup_tail','061')]:check(study/'agents'/worker/'recipe.py',lock['input_recipe_hashes'][name],'input_recipe')
check(coord/'prospective_host.cpp',lock['hosts']['fresh']['source_sha256'],'fresh_host_source')
check(root/'experiments/adaptive-oversampling/run_study.py',lock['score_source_sha256'],'score_source')
check(lockpath,plan['source_lock_sha256'],'evaluation_lock_binding');check(coord/'fresh_holdout.py',plan['recipe_sha256'],'execution_recipe')
structural=dict(two_candidates=set(lock['candidates'])=={'long','support'},two_policies=all(set(v)=={'off','sdkdefault'} for v in lock['candidates'].values()),candidate_modes_all_adaptive=all(v['mode']=='adaptive' for d in lock['candidates'].values() for v in d.values()),base_cells=3*4*4*4==plan['base_cells']==192,primary_outputs=3*2*192==plan['primary_outputs']==1152,anchors=plan['release_anchor_supplement']['outputs']==48,total=plan['total_outputs']==1200,cpu_protocol_excluded=lock['no_cpu_protocol_in_source_lock'] is True,lock_precedes_plan=datetime.datetime.fromisoformat(lock['utc'])<=datetime.datetime.fromisoformat(plan['utc']),plan_written_before_capture=(coord/'fresh_holdout.py').read_text().index('write_json(PLAN,plan)')<(coord/'fresh_holdout.py').read_text().index("anchor=capture("))
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Post-capture/current retained-byte check of pre-output source/evaluation lock; no retroactive pre-build claim',lock_sha256=sha256(lockpath),plan_sha256=sha256(planpath),checks=checks,structural=structural,failed=[x for x in checks if not x['pass_all']],pass_all=all(x['pass_all'] for x in checks) and all(structural.values()),limits=['Capture chronology must also be checked against the plan/report binding; this script does not reconstruct original tool start timestamps.','Input bytes are verified by capture hashes against frozen062 definitions; this review does not regenerate fresh audio.'])
Path(__file__).with_name('final-lock-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(checked=len(checks),hash_failures=len(result['failed']),structural=structural,pass_all=result['pass_all'])))
