"""Independent post-run closure/count/hash/arithmetic audit; executes no plugin/device jobs."""
from pathlib import Path
import hashlib,itertools,json,math,statistics
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;run=json.loads((A/'benchmark-result.json').read_text());plan=json.loads((A/'BENCHMARK-PLAN.json').read_text());prepared=json.loads((A/'benchmark-prepare.json').read_text());fix=json.loads((A/'fix-run.json').read_text());diag=json.loads((A/'diagnostic-run.json').read_text());build=json.loads((A/'fix-build.json').read_text())
assert run['status']=='complete'and run['cold_status']=='pass'and not run['errors']and run['cleanup']['removed'];assert fix['status']=='target_finalizer_cause_and_fix_verified'and fix['cleanup']['removed'];assert diag['cleanup']['removed']
fixtures={f['name']:f for f in prepared['fixtures']};expected_captures={(scope,f,block,lib,policy)for scope in plan['scopes']for f in fixtures for block in plan['blocks']for lib,policies in [('released.so',[0]),('adaptive.so',[0,3]),('fixed.so',[0,3])]for policy in policies}
actual={}
for row in run['captures']:
 key=(row['scope'],row['fixture'],row['block'],row['library'],row['policy']);assert key not in actual;actual[key]=row
 assert row['returncode']==0 and row['bytes']==fixtures[row['fixture']]['frames']*8 and row['nonfinite_words']==0 and row['finite_words']==fixtures[row['fixture']]['frames']*2
assert set(actual)==expected_captures and len(actual)==160
for key,row in actual.items():
 other=('process-host'if key[0]=='host'else'host',*key[1:]);assert row['sha256']==actual[other]['sha256']
for f in fixtures:
 for b in plan['blocks']:
  reference=actual[('host',f,b,'released.so',0)]['sha256']
  for lib in ['adaptive.so','fixed.so']:assert actual[('host',f,b,lib,0)]['sha256']==reference
checks=run['verifications'];assert len(checks)==72
assert sum(v['check']=='released1x_word_parity'for v in checks)==32 and all(v['metrics']['unequal_float_words']==0 for v in checks if v['check']=='released1x_word_parity')
assert sum(v['check']=='adaptive8_fixed8_engineering'for v in checks)==16 and all(v['metrics']['screen_pass']for v in checks if v['check']=='adaptive8_fixed8_engineering')
assert sum(v['check']=='prepacked_wrap_partial_input'for v in checks)==24 and all(v['returncode']==0 and v['result']['verified']for v in checks if v['check']=='prepacked_wrap_partial_input')
expected_timings={(scope,f,b,ref)for scope in plan['scopes']for f in fixtures for b in plan['blocks']for ref in ['released.so','fixed.so']};keys=set();cases=[];ratios={};fixedratios={};max_discrepancy=0
for row in run['timings']:
 key=(row['scope'],row['fixture'],row['block'],row['reference']);assert key not in keys;keys.add(key);assert len(row['pairs'])==4
 values=[]
 for i,pair in enumerate(row['pairs']):
  assert pair['order']==(['reference','candidate']if i%2==0 else['candidate','reference'])
  for label,sample in pair['runs'].items():
   assert sample['returncode']==0
   s=sample['result'];assert s['iterations']==2048 and s['warmup_iterations']==64 and s['cpu_seconds']>0 and math.isfinite(s['cpu_seconds'])and s['wall_seconds']>0
   command=sample['command'];expected_library='adaptive.so'if label=='candidate'else row['reference'];expected_policy=3 if label=='candidate'or row['reference']=='fixed.so'else 0
   assert './'+expected_library in command and (' '+str(expected_policy)+' 0 '+str(fixtures[row['fixture']]['frames'])+' 2048')in command
  a=pair['runs']['reference']['result'];b=pair['runs']['candidate']['result'];values.append(b['cpu_seconds']/a['cpu_seconds'])
 median=statistics.median(values);discrepancy=abs(median-row['median_candidate_over_reference_cpu']);max_discrepancy=max(max_discrepancy,discrepancy);assert discrepancy<1e-12
 entry=dict(scope=row['scope'],case=row['case'],rate=row['rate'],block=row['block'],reference=row['reference'],median_candidate_over_reference_cpu=median,raw_pair_ratios=values)
 cases.append(entry);target=ratios if row['reference']=='released.so'else fixedratios;target.setdefault(row['case'],[]).append(median)
assert keys==expected_timings and len(keys)==64
for name,record in prepared['files'].items():assert sha256(Path(prepared['payload'])/name)==record['sha256']
for library in ['adaptive','fixed']:
 path=Path('/private/tmp/fatstack-arm64-recovery')/(library+'-arm64-finalized.so');assert sha256(path)==prepared['files'][library+'.so']['sha256']
assert diag['cases'][1]['returncode']==139 and diag['cases'][1]['complete_output']and diag['cases'][0]['output_sha256']==diag['cases'][1]['output_sha256']
assert'DIAG destructor_done'in diag['cases'][1]['stderr'];assert fix['cases'][0]['returncode']==23 and fix['cases'][1]['returncode']==0
oldplan=json.loads((A.parent/'target-builds/PLAN.json').read_text());objects={}
for item in oldplan['commands']:
 if item['label'].endswith('-link'):
  for arg in item['argv']:
   if arg.endswith('.o'):objects[arg]=sha256(arg)
report=dict(status='pass',evidence={p.name:sha256(p)for p in[A/'benchmark-result.json',A/'BENCHMARK-PLAN.json',A/'benchmark-prepare.json',A/'fix-run.json',A/'diagnostic-run.json',A/'fix-build.json']},counts=dict(complete_finite_target_captures=160,host_scope_exact_pairs=80,release1x_exact_comparisons=32,adaptive8_fixed8_engineering_screens=16,wrap_partial_input_verifications=24,timing_comparisons=64,alternating_pairs=256,timed_batches=512),max_cpu_ratio_recalculation_error=max_discrepancy,adaptive8_over_release1x={name:dict(min=min(v),max=max(v))for name,v in ratios.items()},adaptive8_over_current_fixed8={name:dict(min=min(v),max=max(v))for name,v in fixedratios.items()},comparison_medians=cases,frozen_original_audio_vendor_object_hashes_observed_after_relink=objects,finalizer_objects={str(p):sha256(p)for p in Path('/private/tmp/fatstack-arm64-recovery').glob('finalizer-arm*.o')},cleanup=dict(diagnostic=diag['cleanup']['removed'],fix_verification=fix['cleanup']['removed'],benchmark=run['cleanup']['removed']),limits=['Ordinary Linux process on actual MPC; no in-app scheduling/deadline/listening qualification.','Four alternating pairs and uncontrolled heterogeneous-core scheduling; ranges of case medians, not confidence intervals.','Fixed8 comparator is current limiter-island topology, not released whole-core8.','Post-run independent audit, not prospective freeze of output/results.'])
write_json(A/'AUDIT.json',report);print(json.dumps({k:report[k]for k in ['counts','adaptive8_over_release1x','adaptive8_over_current_fixed8','cleanup']},indent=2))
