import json,subprocess,shutil,difflib,sys
from pathlib import Path
sys.path.insert(0,'/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages')
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];T=Path('/private/tmp/fatstack-r3-038');B=Path('/private/tmp/fatstack-r3-037')
inc=T/'dsp-lab/src/dsp_lab/include';inc.mkdir(parents=True,exist_ok=True)
shutil.copytree('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab',inc/'dsp_lab',dirs_exist_ok=True)
shutil.copytree(B/'src',T/'src',dirs_exist_ok=True)
s=(B/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_bounded_symmetric_fir.hpp').read_text().replace('#include <cmath>','#include <cmath>\n#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif').replace('BoundedSymmetricFirF32','NeonBoundedSymmetricFirF32').replace('if(maximum_!=o.maximum_','if(b_.empty()||maximum_!=o.maximum_')
old='if(safe){std::size_t k=0;for(;k<b_.size()/2;++k)y+=(p[-std::ptrdiff_t(k)]+p[-std::ptrdiff_t(b_.size()-1-k)])*b_[k];if(b_.size()%2)y+=p[-std::ptrdiff_t(k)]*b_[k];}'
new='''if(safe){std::size_t k=0;
#if defined(__ARM_NEON)
    float32x4_t acc=vdupq_n_f32(0);
    for(;k+4<=b_.size()/2;k+=4){
      auto near=vld1q_f32(p-std::ptrdiff_t(k)-3);
      near=vrev64q_f32(near); near=vextq_f32(near,near,2);
      auto far=vld1q_f32(p-std::ptrdiff_t(b_.size()-1-k));
      auto pair=vaddq_f32(near,far);
      acc=vaddq_f32(acc,vmulq_f32(pair,vld1q_f32(b_.data()+k)));
    }
    // Four independent nonfused lanes; explicitly ordered horizontal reduction.
    y=((vgetq_lane_f32(acc,0)+vgetq_lane_f32(acc,1))+vgetq_lane_f32(acc,2))+vgetq_lane_f32(acc,3);
#endif
    for(;k<b_.size()/2;++k)y+=(p[-std::ptrdiff_t(k)]+p[-std::ptrdiff_t(b_.size()-1-k)])*b_[k];if(b_.size()%2)y+=p[-std::ptrdiff_t(k)]*b_[k];}'''
assert old in s;s=s.replace(old,new)
header=inc/'dsp_lab/runtime_neon_bounded_symmetric_fir.hpp';header.write_text(s);(H/header.name).write_text(s)
(H/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],s.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/'+header.name)))
p=T/'src/LimiterIsland.h';old=p.read_text();new=old.replace('runtime_bounded_symmetric_fir.hpp','runtime_neon_bounded_symmetric_fir.hpp').replace('BoundedSymmetricFirF32','NeonBoundedSymmetricFirF32');p.write_text(new)
(H/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
probe=(H/'probe.cpp').read_text();(T/'probe.cpp').write_text(probe)
commands=[];failures=[]
def run(c):
 commands.append(c);v=subprocess.run(c,capture_output=True,text=True)
 if v.returncode:failures.append({'command':c,'returncode':v.returncode,'stdout':v.stdout,'stderr':v.stderr})
 return v
cc=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc)]
metrics={}
for san in [False,True]:
 c=cc+(['-fsanitize=address,undefined']if san else[])+[str(T/'probe.cpp'),'-I'+str(T),'-o',str(T/('san'if san else'probe'))]
 if run(c).returncode==0:
  v=run([c[-1]])
  if not v.returncode:metrics['sanitized'if san else'native']=json.loads(v.stdout)
base=json.loads((H.parent/'037/result.json').read_text());c=next(c for c in base['commands']if'-dynamiclib'in c);c=[x.replace(str(B)+'/',str(T)+'/')for x in c];c=[x for x in c if not(x.startswith('-I')and'/dsp-lab/'in x)];c.insert(1,'-I'+str(inc));run(c)
# A bounded actual wrapper record; input source and metrics use established study machinery.
if (T/'adaptive.dylib').exists():
 try:
  import importlib.util
  from types import SimpleNamespace
  sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
  spec=importlib.util.spec_from_file_location('fixture',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
  rows=[]
  for w in ['quiet_bass','busy_transients']:
   x,controls=recipe.workload(w,48000)
   for f in ['2x','4x','8x']:
    args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r3-guardband/adaptive.dylib'));ref,_=study.render(args,x,48000,37,controls,f,True);args.plugin=T/'adaptive.dylib';y,trace=study.render(args,x,48000,37,controls,f,True);rows.append({'workload':w,'factor':f,'metrics':study.score(ref,y,48000),'trace':trace})
  metrics['wrapper']=rows
 except Exception as e:failures.append({'wrapper_error':repr(e)})
doc=T/'dsp-lab/docs/NEON_BOUNDED_FIR.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text((H/'README.md').read_text());(H/'dsp-lab.patch').write_text((H/'dsp-lab.patch').read_text()+''.join(difflib.unified_diff([],doc.read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/NEON_BOUNDED_FIR.md')))
files=[H/'README.md',doc,T/'src/Fatstack.cpp',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py',R/'experiments/adaptive-oversampling/run_study.py',H/'run.py',H/'probe.cpp',header,T/'probe',T/'san',p,T/'src/GuardbandCoefficients.h',inc/'dsp_lab/runtime_fir_f32.hpp',T/'adaptive.dylib']
write_json(H/'result.json',{'worker_id':'038','question':'Explicit NEON bounded symmetric postclip decimation','kind':'private DSP Lab kernel and bounded falsification','status':'contracts_and_bounded_wrapper_completed'if not failures else'failures_retained','method':'Four-lane explicit NEON reverse-near load + far load + pair preaddition + nonfused multiply/add; lane-stripe reduction then scalar remainder/center. Bit symmetry, input/history bound, conservative L1 and ordered fallback retained. Only down path changes; up/fused CMSIS unchanged.','commands':commands,'scalar_metrics':metrics,'full_failures':failures,'hashes':{str(p):sha256(p)for p in files if p.exists()},'conclusion':'New explicit SIMD kernel implemented; precision is intentionally regrouped, no exact CMSIS or speed claim. See metrics and failures.','limitations':['No CPU timing, MPC, listening or complete qualification','Per block scan touches taps-1+count samples; per output vector chunk uses 3 vector loads, vrev64+vext, pair add, multiply, add, plus ordered horizontal reduce; scan and shuffle overhead may erase saving','Nonfinite fallback retains IEEE ordered arithmetic; exception/trap equivalence not claimed','Float contract off; no fused SIMD accumulation; lane grouping changes rounding','Only two wrapper workloads, one rate/block and events enabled; inherited guardband response limitations remain'],'artifacts':{'runnable':str(H/'run.py'),'shared_header':str(header),'library':str(T/'adaptive.dylib'),'patch':str(H/'dsp-lab.patch')}})
print(json.dumps({'metrics':metrics,'failures':failures}))
