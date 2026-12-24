"""Fatstack matched warm-output and callback observations; timing stays DSP Lab."""
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('fatstack_cpu_recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)

def main(input_recipe=None, input_source=None, input_label=None):
 p=argparse.ArgumentParser(__doc__);p.add_argument('--candidate',action='append',required=True);p.add_argument('--fixed',action='append',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--untimed',action='store_true');p.add_argument('--quiet-window-confirmed',action='store_true');p.add_argument('--callbacks',type=int,default=1500);p.add_argument('--block',type=int,default=128);a=p.parse_args()
 if not a.untimed and not a.quiet_window_confirmed:p.error('Require coordinator quiet window')
 if min(a.callbacks,a.block)<1 or a.block>4096:p.error('Invalid callback count or block size')
 if a.output.exists():p.error('Fresh output required')
 candidates=dict(v.split('=',1)for v in a.candidate);fixed=dict(v.split('=',1)for v in a.fixed)
 if set(candidates)!=set(fixed):p.error('Each candidate requires explicit own optimized fixed library')
 a.output.mkdir(parents=True)
 if input_recipe is None:
  x,controls=recipe.workload('quiet_bass',48000);x[30000:42000]*=100
 else:x,controls=input_recipe()
 host=Path('/private/tmp/fatstack-r3-callback-host');entries={};references={}
 for name,value in candidates.items():entries[name]=(Path(value),3);entries[name+':fixed8']=(Path(fixed[name]),3);references[name]=name+':fixed8'
 entries['released1x']=(Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'),0)
 results={};audio={}
 try:
  with audio_workspace()as scratch:
   for n,(binary,policy)in entries.items():
    raw=a.output/(n+'.jsonl');trace=a.output/(n+'-trace.json');out=scratch/(n+'.f32');cmd=[str(host),str(binary),'48000',str(a.block),*map(str,controls),str(policy),str(len(x)),str(a.callbacks),str(raw),str(out),str(int(not a.untimed)),str(trace)];r=subprocess.run(cmd,input=x.tobytes(),check=True,capture_output=True);audio[n]=np.fromfile(out,dtype='<f4').reshape(-1,2);rows=[json.loads(s)for s in raw.read_text().splitlines()];t=json.loads(trace.read_text());available=t['counters_available'];rec={'command':cmd,'stderr':r.stderr.decode(errors='replace'),'binary_sha256':sha256(binary),'raw_path':str(raw),'raw_sha256':sha256(raw),'output_sha256':sha256(out),'audio_retained':False,'trace':t,'counters_available':available,'replay_callbacks':sum(r['replayed_frames']>0 for r in rows)if available else None,'observed_replay_frames':sum(r['replayed_frames']for r in rows)if available else None}
    if not a.untimed:
     for key in ['wall_seconds','cpu_seconds']:rec[key]=dict(zip(['p50','p95','p99','max'],map(float,np.quantile([r[key]for r in rows],[.5,.95,.99,1]))))
     rec['max_observed_wall_deadline_ratio']=max(r['wall_seconds']/(r['frames']/48000)for r in rows);rec['worst_wall_events']=sorted(rows,key=lambda r:r['wall_seconds'],reverse=True)[:10]
    results[n]=rec
   for n,ref in references.items():results[n]['warm_vs_own_fixed']=recipe.study.score(audio[ref],audio[n],48000)
  write_json(a.output/'summary.json',{'status':'untimed_validation'if a.untimed else'measured','host_sha256':sha256(host),'host_source_sha256':sha256(Path(__file__).with_name('callback_host.cpp')),'included_source_sha256':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),'recipe_sha256':sha256(Path(__file__)),'input_profile':input_label or 'original_forced_hot','input_recipe_sha256':sha256(Path(input_source)) if input_source else None,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'rate':48000,'block':a.block,'controls':controls,'warmup':'3complete clips+64callbacks, same continuous cyclic schedule as batchCPU adapter','quality_scope':'Complete measured-window outputs against candidate own fixed8; warmup not captured; cold whole records separate. Released1x is cost baseline, not a fixed8 quality target.','timing_scope':'Single-callback DSP Lab measure_batch instrumentation included; host output copies/counter reads outside clock.','limits':['One serial capture per library, not paired comparative speed evidence or actual MPC WCET/deadline.','Raw local vectors hashed, disposable audio removed.','Absent optional counter export explicitly marked unavailable; zero-filled raw counter fields are placeholders, not observed work.','Selected/replay counters alone do not quantify physical work.','Private helper has no effect on production SDK or plugin.'],'cases':results});print({n:r.get('wall_seconds')for n,r in results.items()})
 except Exception as exc:
  stderr=getattr(exc,'stderr',None)
  if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
  write_json(a.output/'FAILURE.json',{'status':'failed','error':str(exc),'stderr':stderr,'completed_cases':len(results)});raise

if __name__=='__main__':main()
