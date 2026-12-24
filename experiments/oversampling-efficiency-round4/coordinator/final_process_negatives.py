"""Preserved failed message assertion; separately qualify final host negative controls."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import subprocess,json,sys,datetime,math
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=Path('/private/tmp/fatstack-r4-process-host-negative-supplement');assert not OUT.exists();OUT.mkdir()
prior=HERE/'results/final-process-host.json';old=json.loads(prior.read_text());assert old['status']=='failed' and len(old['cases'])==72 and all(r['render_exact']and r['summary']['verified']for r in old['cases'])
plan=json.loads((HERE/'final-process-host-plan.json').read_text());assert plan['source_hashes']['process_call_host_final.cpp']==sha256(HERE/'process_call_host_final.cpp')
protocol={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'purpose':'Original72positive cases remain valid; overall run stopped on a too-specific negative error-message expectation. Preserve failed record, rerun negatives under this explicit corrected criterion.','prior_sha256':sha256(prior),'positive_cases':72,'source_sha256':sha256(HERE/'process_call_host_final.cpp'),'corrupt_expected':['Wrapped output mismatch','Prepared input mutated'],'partial_expected':['Partial-block schedule mismatch'],'limits':'New negative executions, not reconstructed original stderr. No performance clocks or fresh holdout inputs. No source changes.'};write_json(HERE/'final-process-negatives-plan.json',protocol)
result={'status':'running','plan_sha256':sha256(HERE/'final-process-negatives-plan.json'),'commands':[],'negative_controls':[]}
try:
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 x,controls=recipe.workload('quiet_bass',48000);x=x[:16397]
 for name,macro,expected in [('corrupt','FATSTACK_VERIFY_CORRUPT_PREPARED',protocol['corrupt_expected']),('partial','FATSTACK_VERIFY_IGNORE_PARTIAL',protocol['partial_expected'])]:
  cmd=old['commands'][0]['argv'].copy();cmd.insert(1,'-D'+macro+'=1');cmd[cmd.index('-o')+1]=str(OUT/name);p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});assert p.returncode==0,p.stderr
  cmd=[str(OUT/name),'verify','/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib','48000','128',*map(str,controls),'0','0',str(len(x)),str(math.ceil(len(x)/128)+7)]
  p=subprocess.run(cmd,input=x.tobytes(),capture_output=True);stderr=p.stderr.decode(errors='replace');assert p.returncode!=0 and any(s in stderr for s in expected)
  result['negative_controls'].append({'name':name,'argv':cmd,'exit':p.returncode,'stderr':stderr,'stdout_bytes':len(p.stdout)})
 result['status']='complete';result['negative_controls_rejected']=2
finally:write_json(HERE/'results/final-process-negatives.json',result)
assert result['status']=='complete'
write_json(HERE/'results/final-process-readiness.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ready_from_explicit_combined_records','positive_record':{'path':str(prior),'sha256':sha256(prior),'overall_status':'failed_on_negative_message_assertion','wrapped_exact':72,'render_exact':72},'negative_supplement':{'path':str(HERE/'results/final-process-negatives.json'),'sha256':sha256(HERE/'results/final-process-negatives.json'),'rejections':2},'host':{'path':'/private/tmp/fatstack-r4-process-host-final/host','sha256':sha256('/private/tmp/fatstack-r4-process-host-final/host')},'source_sha256':sha256(HERE/'process_call_host_final.cpp'),'limits':plan['limits']})
print(result['negative_controls'])
