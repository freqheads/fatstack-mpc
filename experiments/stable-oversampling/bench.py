"""Serial measured CPU pairs for the actual Fatstack auto profile and two baselines."""
import argparse,sys,json,subprocess,hashlib,os
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.benchmark import paired_order,summarize_pairs
from dsp_lab.provenance import write_json,sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'adaptive-oversampling'))
import run_study as shared_cases
p=argparse.ArgumentParser(__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--released',type=Path,required=True);p.add_argument('--off-only',action='store_true');a=p.parse_args();rate=48000;block=128;rows=[];workloads=[];policy='1x' if a.off_only else '8x';stem='cpu-off' if a.off_only else 'cpu'
for name in ('quiet_bass','quiet_fullband','strong_bass','wide_noise','quiet_to_hot','silence_wake'):
 seconds=4.2 if name=='silence_wake' else 1.5
 t=signals.time_axis(rate,round(rate*seconds));n=len(t);controls=[30,20,-6]
 if name=='quiet_bass':x=signals.stereo(signals.tone(t,113.731,.07),signals.tone(t,113.731,-.031))
 elif name=='quiet_fullband':x=signals.stereo(signals.normal_noise(.01,n,seed=19473));controls=[0,0,0]
 elif name=='strong_bass':x=shared_cases.fixture('bass_sine',rate,1.5);controls=[65,60,0]
 elif name=='wide_noise':x=shared_cases.fixture('wide_noise',rate,1.5)
 elif name=='quiet_to_hot':
  v=signals.normal_noise(.015,n,seed=rate+274)+signals.tone(t,127.371,.04);v[(t>.531)&(t<1.137)]*=17.3;x=signals.stereo(v,v*.417)
 else:
  v=signals.tone(t,373.173,.07);v[(t>.6)&(t<3.5)]=0;x=signals.stereo(v,-v*.31);controls=[55,35,0]
 x[t<.031]=0;x[t>seconds-.12]=0
 ref=shared_cases.render(SimpleNamespace(output=a.capture,plugin=a.capture/'island.dylib'),x,rate,block,controls,policy)[0]
 out=shared_cases.render(SimpleNamespace(output=a.capture,plugin=a.capture/'auto.dylib'),x,rate,block,controls,policy)[0]
 quality=shared_cases.score(ref,out,rate)
 workloads.append((name,x,controls,quality))
write_json(a.capture/(stem+'-workload-quality.json'),{'cases':[{'workload':name,'controls':controls,'source_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':quality} for name,x,controls,quality in workloads]})
# No builds or waveform renders overlap the paired timing phase below.
for name,x,controls,quality in workloads:
 for baseline,library in ([('released_1x',a.released)] if a.off_only else [('same_topology_8x',a.capture/'island.dylib'),('released_full_core_8x',a.released)]):
  pairs=[];load_before=os.getloadavg()
  for order in paired_order(4):
   runs={}
   for label in order:
    args=SimpleNamespace(output=a.capture,plugin=library if label=='reference' else a.capture/'auto.dylib')
    command=shared_cases.command(args,'benchmark',rate,block,controls,policy,False,len(x),4096)
    result=subprocess.run(command,input=x.astype('<f4').tobytes(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    runs[label]=json.loads(result.stdout)
   pairs.append({**runs,'order':list(order),'workload':name,'rate':rate,'block':block})
  row={'workload':name,'controls':controls,'baseline':baseline,'quality_vs_same_topology':quality,'quality_reference_factor':policy,'source_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'reference_binary_sha256':sha256(library),'candidate_binary_sha256':sha256(a.capture/'auto.dylib'),'load_average_before':list(load_before),'load_average_after':list(os.getloadavg()),'timing':summarize_pairs(pairs)};rows.append(row)
  write_json(a.capture/(stem+'.json'),{'status':'running','native_only':True,'cases':rows})
  print(name,baseline,row['timing']['statistics']['cpu']['reduction_percent']['median'],flush=True)
write_json(a.capture/(stem+'.json'),{'status':'complete','native_only':True,'no_exclusive_machine_window':True,'cases':rows})
