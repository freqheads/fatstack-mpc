"""Prospective higher-factor follow-up for two retained44.1k reference-limit cases."""
from pathlib import Path
import ctypes,datetime,hashlib,importlib.util,json,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace
from highrate_reference import highrate_reference
A=Path(__file__).resolve().parent;R=A.parents[2]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not(A/'highrate-PLAN.json').exists(),'Preserve prior attempts'
prior=json.loads((A/'observer-result.json').read_text());recipe=R/'experiments/oversampling-efficiency-round4/agents/061/recipe.py';capfile=Path('/private/tmp/fatstack-promotion-rate-panel-observer/capture.dylib');refmodule=A/'highrate_reference.py';host=Path('/private/tmp/fatstack-r4-prospective-host-final/host');libs={'released1x':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'),'adaptive':Path('/private/tmp/fatstack-r4-noise-package/wheel-support-adaptive-off.dylib')}
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Extend reference rate qualification for44.1k Color-event cases that failed32to64 peak gate. Re-run64 independently before128/256 comparison, preserve earlier failures.',rate=44100,callbacks=[128,511],profile='automation_startup_tail',factors=[64,128,256],support=512,reference='Unchanged fixedGaussian/sinc Double policy; independent SciPy supports longer high-rate taps. Append480zero preclip frames to actual extended upstream.',gates='Existing whole-record score thresholds unchanged; require128to256 engineering convergence and unchanged64 output hash. Measure candidate1x vs reference256; no listening inference.',locks=dict(runner=sha256(A/'highrate.py'),reference_recipe=sha256(refmodule),derived_from=sha256(A.parent/'fixed-response-reference/independent.py'),prior=sha256(A/'observer-result.json'),capture=sha256(capfile),host=sha256(host),input_recipe=sha256(recipe),libraries={k:sha256(p)for k,p in libs.items()}),limits=['Two selected reference failures; not new blind holdout.','Actual candidate and gates unchanged. No MPC/CPU/listening evidence.'])
write_json(A/'highrate-PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'highrate-PLAN.json'),cases=[])
cap=ctypes.CDLL(str(capfile));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,dp];cap.capture.restype=None
oldcap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');oldcap.postgain.restype=ctypes.c_float;post=np.float32(oldcap.postgain())
spec=importlib.util.spec_from_file_location('original_input_recipe',recipe);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
try:
 with audio_workspace()as work:
  for block in plan['callbacks']:
   x=np.pad(m.workload(44100)[0],((0,1536),(0,0)));c=np.empty((len(x),8));cap.capture(x,len(x),44100,block,1,c)
   old=next(r for r in prior['cells']if r['rate']==44100 and r['profile']==plan['profile']and r['block']==block);assert digest(c)==old['capture_sha256']
   ys={f:highrate_reference(c,f,post)for f in plan['factors']};assert digest(ys[64])==old['reference_sha256'],'Independent64 reference does not reproduce frozen output'
   row=dict(block=block,recapture_exact=True,independent64_exact=True,convergence={},quality={},output_hashes={str(f):digest(y)for f,y in ys.items()})
   for lo,hi in [(64,128),(128,256)]:row['convergence'][str(lo)+'to'+str(hi)]=study.score(ys[hi],ys[lo],44100)
   for label,library in libs.items():
    f=1 if label=='released1x' else 8;command=[str(host),str(library),'44100',str(block),str(f),'1',str(len(x)),str(work/'trace.json')];y=render_float32(command,x)
    expected=next(r['output_sha256']for r in old['outputs']if r['label']==label and r['ceiling']==f);assert digest(y)==expected
    row['quality'][label]=study.score(ys[256],np.pad(y,((480,0),(0,0))),44100)
   row['rms_improvement_over1x_db']=row['quality']['released1x']['residual_rms_dbfs']-row['quality']['adaptive']['residual_rms_dbfs'];result['cases'].append(row);write_json(A/'highrate-result.json',result);print(block,{k:(v['screen_pass'],v['residual_peak_dbfs'])for k,v in row['convergence'].items()},'improvement',row['rms_improvement_over1x_db'],flush=True)
 result['status']='complete_higher_rate_convergence_pass'if all(c['convergence']['128to256']['screen_pass']for c in result['cases'])else'complete_retained_reference_failures'
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'highrate-result.json',result)
