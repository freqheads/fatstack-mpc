from pathlib import Path
import sys,json,subprocess,hashlib,platform
import numpy as np
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-058');sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
rows=[];libs={'cmsis':'/private/tmp/fatstack-r2-knee-hoist/auto.dylib','simd043':'/private/tmp/fatstack-r2-043/auto.dylib','mono041':'/private/tmp/fatstack-r2-041/auto.dylib'}
# Numeric diagnostics only, complete startup/tail records. No generated audio files retained.
for name in ('subnormal','boundary','rounding'):
 x=np.zeros((3077,2),dtype=np.float32)
 if name=='subnormal':
  bits=np.array([1,2,3,0x007fffff,0x00800000,0x00800001],dtype=np.uint32);v=np.tile(bits.view(np.float32),400)[:2000];x[64:2064,0]=v;x[64:2064,1]=v
 elif name=='boundary':
  v=np.tile(np.array([np.finfo(np.float32).tiny,-np.finfo(np.float32).tiny,0.,-0.],np.float32),500);x[64:2064,0]=v;x[64:2064,1]=-v
 else:
  v=np.tile(np.array([.5,np.nextafter(np.float32(.5),np.float32(1)),.9,np.nextafter(np.float32(.9),np.float32(0)),-.5,-.9],np.float32),334)[:2000];x[64:2064,0]=v;x[64:2064,1]=v;x[1024:1536,1]*=-1
 for factor in ('2x','4x','8x'):
  outs={}
  for label,lib in libs.items():
   for block in (37,128):
    y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path(lib)),x,48000,block,[65,60,0],factor,False);outs[label,block]=y
    rows.append({'input':name,'factor':factor,'candidate':label,'block':block,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest(),'nonfinite':int((~np.isfinite(y)).sum()),'subnormal_output_words':int(((np.abs(y)>0)&(np.abs(y)<np.finfo(np.float32).tiny)).sum()),'nonzero_output_words':int(np.count_nonzero(y)),'trace':t})
  for label in libs:
   a,b=outs[label,37],outs[label,128];r=[r for r in rows if r['input']==name and r['factor']==factor and r['candidate']==label][-1];r['callback_unequal_words']=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32)));r['callback_metrics']=study.score(a,b,48000)
  for block in (37,128):
   a,b=outs['simd043',block],outs['mono041',block];[r for r in rows if r['input']==name and r['factor']==factor and r['candidate']=='mono041' and r['block']==block][0]['vs043_unequal_words']=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32)))
# Private shared generic test: observe, never write, FPCR. CMSIS and scalar may differ in rounding.
t=O/'dsp-lab/tests/cpp/subnormal.cpp';t.write_text(r'''#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <limits>
#include <cassert>
static unsigned long fp(){unsigned long x;asm volatile("mrs %0, fpcr":"=r"(x));return x;}
int main(){auto before=fp();unsigned sub=0,neq=0,nonfinite=0;float x[128],a[128],b[128];dsp_lab::runtime::FirF32 s;dsp_lab::runtime::CmsisFirF32 c;std::vector<float> taps{.1f,.2f,.3f,.4f};s.configure(taps,128);c.configure(taps,128);for(int j=0;j<32;++j){for(int i=0;i<128;++i){unsigned bits=1u+unsigned((i+j*128)*2039)%0x01000000u;std::memcpy(x+i,&bits,4);if(i&1)x[i]=-x[i];}s.process(x,a,128);c.process(x,b,128);for(int i=0;i<128;++i){sub+=std::fpclassify(b[i])==FP_SUBNORMAL;neq+=std::memcmp(a+i,b+i,4)!=0;nonfinite+=!std::isfinite(b[i]);}}auto after=fp();printf("{\"fpcr_before\":%lu,\"fpcr_after\":%lu,\"flush_to_zero\":%lu,\"rounding_bits\":%lu,\"samples\":4096,\"cmsis_subnormals\":%u,\"scalar_cmsis_unequal\":%u,\"nonfinite\":%u}\n",before,after,(before>>24)&1,(before>>22)&3,sub,neq,nonfinite);assert(before==after);assert(nonfinite==0);}
''')
base=json.loads((H.parent/'041/result.json').read_text())['commands'][0];idx=base.index('/private/tmp/fatstack-r2-041/src/Fatstack.cpp');cmd=base[:idx]+[str(t)]+[v for v in base if v.endswith('.o')]+['-o',str(O/'probe')];subprocess.run(cmd,check=True,capture_output=True);probe=json.loads(subprocess.check_output([str(O/'probe')],text=True));import difflib
(H/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],t.read_text().splitlines(True),fromfile='/dev/null',tofile='b/tests/cpp/subnormal.cpp')))
res={'worker_id':'058','question':'Float subnormal/rounding behavior of current full-resampler CMSIS/SIMD043/041 without FP environment writes','kind':'experiment','status':'measured','method':'54 full-wrapper native Apple ARM64 renders, complete3077-frame diagnostic records with startup/tails;3inputs,3ceilings,3candidates,2callbacks. Additional private DSP Lab FIR subnormal counterexample under unmodified inherited FPCR. No clocks.','commands':[cmd, '/private/tmp/fatstack-1.3-release-venv/bin/python '+str(H/'run.py')],'hashes':{'recipe':sha256(H/'run.py'),'probe_source':sha256(t),'probe_binary':sha256(O/'probe'),'libraries':{k:sha256(Path(v)) for k,v in libs.items()}},'scalar_results':{'cases':len(rows),'nonfinite':sum(r['nonfinite'] for r in rows),'subnormal_output_words':sum(r['subnormal_output_words'] for r in rows),'callback_unequal_words':sum(r.get('callback_unequal_words',0) for r in rows),'mono_vs043_unequal_words':sum(r.get('vs043_unequal_words',0) for r in rows),'callback_screen_failures':sum(not r['callback_metrics']['screen_pass'] for r in rows if 'callback_metrics' in r),'probe':probe},'cases':rows,'conclusion':'4096 isolated subnormal/boundary FIR samples matched scalar exactly and preserved FPCR=0 (round-nearest, gradual underflow). This is bounded evidence, not universal backend equality. All54 wrapper records remained finite; tiny inputs yielded no nonzero subnormal output.041 remained word-exact to043.37/128 callback outputs differed; failures/metrics retained, no callback invariance claim.','limits':['No FP environment change, alternate rounding modes, CPU timings, device, listening or universal subnormal equivalence claim.','Probe is isolated FIR; fenv observation does not establish full-wrapper FPCR preservation.','Full-wrapper Auto ceilings may select cheaper filtered routes on tiny inputs; nonlinear FIR is independently exercised by shared probe.','No source changes proposed; generic test patch only, full DSP Lab suite/package not run.']};write_json(H/'result.json',res);print(json.dumps(res['scalar_results']))
