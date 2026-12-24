"""Frozen Fatstack final serial measurement protocol; no builds or parallel jobs."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import json,sys,subprocess,datetime,os
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];PLAN=HERE/'final-cpu-plan.json';RESULT=HERE/'results/final-cpu-run.json';PROGRESS=HERE/'results/final-cpu-progress.json'
assert not PLAN.exists() and not RESULT.exists()
fresh=json.loads((HERE/'results/fresh-holdout.json').read_text());assert fresh['status']=='complete'and fresh['summary']['capture_failures']==0
assert all(r['screen_pass']==384 and r['release1x_exact']==96 for r in fresh['summary']['candidates'].values())
lock=json.loads((HERE/'final-source-lock.json').read_text());readiness=json.loads((HERE/'results/final-process-readiness.json').read_text());assert readiness['status']=='ready_from_explicit_combined_records'
commands=[]
for scope,host in [('historical','/private/tmp/fatstack-stable-island-final/host'),('process-call','/private/tmp/fatstack-r4-process-host-final/host')]:
 for ceiling in ['1x','2x','4x','8x']:
  baselines=['released1x',ceiling,'parent']if ceiling!='8x'else['released1x','2x','4x','8x','parent'];output=HERE/'results'/('final-cpu-'+scope+'-'+ceiling);assert not output.exists()
  cmd=[sys.executable,str(HERE/'cpu_final.py'),'--host',host,'--parent','/private/tmp/fatstack-r4-001/off/adaptive.dylib']
  for label in ['long','support']:cmd+=['--candidate',label+'='+lock['candidates'][label]['off']['path'],'--fixed',label+'='+lock['fixed_cpu_controls'][label]['off']['path']]
  cmd+=['--output',str(output),'--workloads','quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot','--blocks','128','511','--ceilings',ceiling,'--baselines',*baselines,'--pairs','4','--phase','final','--quiet-window-confirmed']
  commands.append({'scope':scope,'ceiling':ceiling,'baselines':baselines,'output':str(output),'argv':cmd,'comparisons':5*2*2*len(baselines)})
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_lock_sha256':sha256(HERE/'final-source-lock.json'),'fresh_report_sha256':sha256(HERE/'results/fresh-holdout.json'),'recipe_sha256':sha256(Path(__file__)),'adapter_sha256':sha256(HERE/'cpu_final.py'),'host_hashes':{c['scope']:sha256(c['argv'][c['argv'].index('--host')+1])for c in commands},'commands':commands,'comparisons_per_scope':280,'total_comparisons':560,'pairs_per_comparison':4,'total_pairs':2240,'policy':'Contraction-off wrappers with unchanged vendor objects; functional qualification covers both wrapper policies separately.','warmup':'3completeclips+64callbacks; thenonecompletecallbackcycle continuousstate, noevents.','clock_boundary':'Historical Run.process source includes packing/peak/plugin/modeaccounting; supplementalprepackedcall+cursor. No subtraction. Setup/outputinterleaveexcluded. Plugin in-process metering remains included; no editor painting.','quiet':'Coordinator FINAL_QUIET_READY with99childrenstopped; rootqualificationscomplete. No machinewide exclusivity claim.','limits':['NativeMac only, no MPC/ARM32 CPU or listening.','No numeric approved CPU/hearing cutoff.','Actual released1x is primary cost denominator; fixed modes are current limiter-only topology, not released full-core factors.','Parent baseline is older adaptive prototype with known unsafe tail handover; speed alone cannot promote it.','End-buffer checksum is not complete-output verification and can contain stale suffix; untimed wraps verified separately.']};assert sum(c['comparisons']for c in commands)==560;write_json(PLAN,plan)
result={'status':'running','plan_sha256':sha256(PLAN),'commands':[]};write_json(RESULT,result)
try:
 for index,entry in enumerate(commands):
  write_json(PROGRESS,{'phase':index+1,'of':8,'scope':entry['scope'],'ceiling':entry['ceiling'],'comparisons_complete_in_phase':0,'phase_comparisons':entry['comparisons'],'status':'running'})
  proc=subprocess.Popen(entry['argv'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=ROOT);lines=[]
  for line in proc.stdout:
   lines.append(line.rstrip());write_json(PROGRESS,{'phase':index+1,'of':8,'scope':entry['scope'],'ceiling':entry['ceiling'],'comparisons_complete_in_phase':len(lines),'phase_comparisons':entry['comparisons'],'status':'running'})
  stderr=proc.stderr.read();code=proc.wait();result['commands'].append({'scope':entry['scope'],'ceiling':entry['ceiling'],'exit':code,'stdout_lines':lines,'stderr':stderr,'output':entry['output']});write_json(RESULT,result);assert code==0,stderr
  print(entry['scope'],entry['ceiling'],'complete',len(lines),flush=True)
 result['status']='complete';write_json(PROGRESS,{'phase':8,'of':8,'status':'complete','total_comparisons':560,'total_pairs':2240})
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(RESULT,result)
