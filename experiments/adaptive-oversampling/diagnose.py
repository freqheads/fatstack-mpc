"""Post-screen Fatstack adapter and steady/transition diagnostics; no policy tuning."""
from pathlib import Path
import argparse,json,subprocess,hashlib
import numpy as np
from dsp_lab.metrics import rms,db,harmonic_levels
from dsp_lab.provenance import write_json,sha256
import run_study as study

p=argparse.ArgumentParser(__doc__);p.add_argument('--sdk',type=Path,required=True);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
build=json.loads((a.output/'build.json').read_text())
cmd=build['build_command'].copy();cmd[-3]=str(study.HERE/'audit.cpp');cmd[-1]=str(a.output/'audit');cmd.insert(1,'-fsanitize=address,undefined')
subprocess.run(cmd,check=True,capture_output=True)
r=subprocess.run([str(a.output/'audit'),str(a.plugin)],capture_output=True,text=True,check=True)
audit=json.loads(r.stdout);audit['scope']='Study host/control/latency adapter instrumented; released plugin itself is not sanitizer-instrumented by this command.';audit['build_command']=cmd;audit['binary_sha256']=sha256(a.output/'audit')
repeat=[];steady=[];transitions=[]
for rate in (44100,48000,96000):
 for block in (37,128):
  x=study.fixture('mid_sine',rate,1.5)
  for controls in ([0,0,0],[30,20,-6]):
   y,_=study.render(a,x,rate,block,controls,'8x');z,_=study.render(a,x,rate,block,controls,'8x')
   unequal=int(np.count_nonzero(y.view(np.uint32)!=z.view(np.uint32)));assert unequal==0
   repeat.append({'rate':rate,'block':block,'controls':controls,'float_words':int(y.size),'unequal':unequal})
# Secondary, explicitly selected steady windows, never substituted for whole-record scores.
for controls in ([0,0,0],[30,20,-6],[65,60,0]):
 x=study.fixture('bass_sine',48000,1.5);ys={mode:study.render(a,x,48000,128,controls,mode)[0] for mode in ('2x','4x','8x')}
 rows={}
 for mode,y in ys.items():
  rows[mode]={'steady_rms_dbfs':db(rms(y[24000:57600].astype(float))),'83Hz_fundamental_dbfs':harmonic_levels(y,83,48000,start_frame=24000,stop_frame=57600,max_harmonics=1)[0]}
 steady.append({'probe':'83Hz stereo sine','controls':controls,'secondary_window_seconds':[.5,1.2],'modes':rows})
x=study.fixture('mid_sine',48000,1.5);controls=[65,60,0];reference,_=study.render(a,x,48000,128,controls,'8x')
for policy in ('switch_8_to_4','switch_4_to_8'):
 y,selection=study.render(a,x,48000,128,controls,policy)
 regions={}
 for name,start,end in [('before_switch',.5,.74),('switch_and_recovery',.75,1.0),('late',1.1,1.35)]:
  d=y[round(start*48000):round(end*48000)].astype(float)-reference[round(start*48000):round(end*48000)]
  regions[name]={'seconds':[start,end],'residual_rms_dbfs':db(rms(d)),'residual_peak_dbfs':db(np.abs(d).max())}
 transitions.append({'policy':policy,'selection':selection,'secondary_diagnostics':regions})
write_json(a.output/'diagnostics.json',{'status':'complete','audit':audit,'repeatability':repeat,'steady_fundamental':steady,'transition_windows':transitions,'notes':['Secondary windows diagnose failures; no gain/delay fit, and no replacement of original whole-record metrics.','At host96kHz,8x requests768kHz but core processingRate clamps384kHz. That reference is not a valid higher-fidelity oracle. Original measurements are retained, not silently excluded.','An initial CPU summary aborted because policy metadata overwrote a reserved candidate timing key. Fixed before the retained CPU cohort; no algorithm or gate changed.'],'current_recipe_sha256':sha256(study.HERE/'run_study.py')})
print('PASS',audit['control_schema_latency_cases'],'adapter checks;',len(repeat),'bit-identical8x repeats')
