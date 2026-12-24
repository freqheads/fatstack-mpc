from pathlib import Path
import json,subprocess,sys,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
import numpy as np
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r2-090');O.mkdir(exist_ok=True)
base=json.loads((R/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text())
original=next(c for c in base['commands'] if any(v.endswith('/src/Fatstack.cpp') for v in c))
commands=[];rows=[]
for label,stage in [('cmsis_lut',Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/src')),('simd',Path('/private/tmp/fatstack-r2-043/src'))]:
 cmd=[];skip=False
 for v in original:
  if skip:skip=False;continue
  if v=='-o':skip=True;continue
  if v in ['-shared','-dynamiclib'] or v.endswith('/src/Fatstack.cpp'):continue
  cmd.append(v)
 cmd+=['-DSRC="'+str(stage/'Fatstack.cpp')+'"',str(A/'probe.cpp'),'-o',str(O/label)]
 subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
 out=subprocess.check_output([str(O/label)],text=True);data=json.loads(out);write_json(A/(label+'-delay.json'),data)
 rows.append({'candidate':label,'rows':data,'binary_sha256':sha256(O/label),'plugin_source_sha256':sha256(stage/'LimiterIsland.h')})
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
sdk=[]
x=np.zeros((22000,2),np.float32);x[256]=[1e-4,-.7e-4];x[20000]=[1e-4,-.7e-4]
for label,library in [('cmsis_lut',Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib')),('simd',Path('/private/tmp/fatstack-r2-043/auto.dylib'))]:
 for policy in ['1x','2x','4x','8x']:
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=library),x,48000,37,(0,0,0),policy)
  peaks=[int(np.argmax(np.abs(y[t:t+128,0]))) for t in [256,20000]]
  sdk.append({'candidate':label,'ceiling':policy,'sdk_initial_delay_assertion':32,'peaks':peaks,'trace':tr,'plugin_sha256':sha256(library),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest()})
  np.save(O/(label+'-'+policy+'.npy'),y)
allrows=[r for c in rows for r in c['rows']];events=[e for r in allrows for e in r['impulses']]
result={'worker_id':'090','question':'Actual product and route impulse delay, including route transitions','kind':'experiment','status':'measured','method':'Native AppleARM64 actual full SDK wrapper host asserts initialDelay32; independent public FatstackLimiterIsland capture exercises cold nonlinear, settled fused, unsafe hot promotion and explicit ceiling change. Actual shared CMSIS kernels and SIMD block, no substituted kernel. Peak/group-delay32 distinguished from FIR precursor onset. Whole records retained local; no gain/delay fit.','commands':commands,'scalar_results':{'direct_route_records':len(allrows),'impulses':len(events),'peak32':sum(e['peak_delay']==32 for e in events),'ceiling_violations':sum(r['ceiling_violations'] for r in allrows),'observed_routes':sorted(set(v for r in allrows for v in r['routes'])),'sdk_records':len(sdk),'sdk_peak32':sum(p==32 for r in sdk for p in r['peaks'])},'direct':rows,'sdk':sdk,'reference_policy':{'product_delay_frames':32,'003_long_reference_delay_frames':128,'declared_analytical_padding_product_vs_reference':96,'padding_is_product_latency':False},'hashes':{'recipe':sha256(Path(__file__)),'probe':sha256(A/'probe.cpp'),'input':hashlib.sha256(x.tobytes()).hexdigest()},'conclusion':'See measured counts: impulse peak delay checked across actual routes and events; this does not certify complete transition fidelity.','limits':['Native execution only, no actual MPC or ARM32 execution.','Impulse peak/group delay is not causal onset: linear phase FIR pre-ringing starts earlier than32.','Isolated impulse cases do not qualify repeated driven ceiling-change discontinuity;064 studies handover separately.','Reference128 delay is only analytical comparison convention; no reference change to product delay.','No CPU timings or listening claims.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
