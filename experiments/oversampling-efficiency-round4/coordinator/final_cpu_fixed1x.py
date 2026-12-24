"""Explicit prospective direct-current-fixed1x supplement; primary timings immutable."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import json,subprocess,datetime,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];PLAN=HERE/'final-cpu-fixed1x-plan.json';REPORT=HERE/'results/final-cpu-fixed1x.json'
assert not PLAN.exists() and not REPORT.exists();primary=json.loads((HERE/'results/final-cpu-run.json').read_text());assert primary['status']=='complete'
base=json.loads((HERE/'final-cpu-plan.json').read_text());commands=[]
for entry in base['commands']:
 if entry['ceiling']!='8x':continue
 cmd=entry['argv'].copy();start=cmd.index('--baselines')+1;end=cmd.index('--pairs');cmd[start:end]=['1x'];output=HERE/'results'/('final-cpu-fixed1x-'+entry['scope']);assert not output.exists();cmd[cmd.index('--output')+1]=str(output);commands.append({'scope':entry['scope'],'argv':cmd,'output':str(output),'comparisons':20})
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reason':'Before inspecting ratios, direct selected8x versus current same-source fixed1x coverage was found absent from primary protocol. Preserve primary560comparisons; add this explicit comparator with unchanged candidate/gates/fixtures.','primary_plan_sha256':sha256(HERE/'final-cpu-plan.json'),'primary_results_sha256':sha256(HERE/'results/final-cpu-run.json'),'source_lock_sha256':sha256(HERE/'final-source-lock.json'),'adapter_sha256':sha256(HERE/'cpu_final.py'),'commands':commands,'comparisons':40,'pairs':160,'combined_with_primary':{'comparisons':600,'pairs':2400},'quiet':'Same coordinator finalquiet, no builds/renders/newagents; no machinewide exclusivity claim.'};write_json(PLAN,plan);result={'status':'running','plan_sha256':sha256(PLAN),'commands':[]}
try:
 for entry in commands:
  p=subprocess.run(entry['argv'],capture_output=True,text=True,cwd=ROOT);result['commands'].append({'scope':entry['scope'],'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'output':entry['output']});write_json(REPORT,result);assert p.returncode==0,p.stderr;print(entry['scope'],'fixed1x supplement complete',flush=True)
 result['status']='complete'
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(REPORT,result)
