"""Bounded nonlinear decimator pruning; no CPU clocks."""
from pathlib import Path
import json,shutil,subprocess,sys,importlib.util,difflib,hashlib
import numpy as np
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-026');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')
s=base.read_text().replace('fir32_detail','sparse32_detail').replace('FirF32','SparseFirF32')
s=s.replace('const float coefficient=coeffs_[k];','const float coefficient=coeffs_[k]; if(coefficient==0.f)continue;')
s=s.replace('for(std::size_t k=0;k<coeffs_.size();++k)value+=p[-static_cast<std::ptrdiff_t>(k)]*coeffs_[k];','for(std::size_t k=0;k<coeffs_.size();++k)if(coeffs_[k]!=0.f)value+=p[-static_cast<std::ptrdiff_t>(k)]*coeffs_[k];')
header=inc/'runtime_sparse_fir_f32.hpp';header.write_text(s)
api=OUT/'dsp-lab/docs/api/runtime_sparse_fir_f32.md';api.parent.mkdir(parents=True,exist_ok=True);api.write_text('''# Sparse Float FIR proposal\nSame configure/reserve/reset/process ownership, bounds, coefficient order, stride and no-allocation contracts as worker001 FirF32. Exactly zero coefficients omit their multiply/add; finite inputs required. IEEE signed-zero/nonfinite parity is NOT universal; omitting zero*Inf changes NaN behavior, so this prototype is not qualified for production finite-overflow semantics. All retained coefficient/state positions remain, preserving mathematical group delay. This kernel does not choose coefficients or error budgets; those are caller policy. Example: SparseFirF32 f; f.configure({0.f,1.f,0.f},64); produces one-sample delayed input. No CPU benefit inferred from arithmetic omission.\n''')
test=OUT/'dsp-lab/tests/cpp/sparse.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text('''#include <dsp_lab/runtime_sparse_fir_f32.hpp>\n+#include <cassert>\n+int main(){dsp_lab::runtime::SparseFirF32 f;f.configure({0.f,1.f,0.f},4);float x[]={1,2,3,4},y[4];assert(f.process(x,y,4));assert(y[0]==0&&y[1]==1&&y[3]==3);f.reserve(8);float z[4]={};assert(f.process(z,y,4));assert(y[0]==4&&y[1]==0);f.reset();assert(f.process(z,y,4));for(float a:y)assert(a==0);assert(!f.process(z,y,9));}\n'''.replace('\n+','\n'))
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True);h=stage/'LimiterIsland.h';original=h.read_text();v=original.replace('runtime_fir_f32.hpp','runtime_sparse_fir_f32.hpp').replace('FirF32','SparseFirF32')
v=v.replace('for(int c=0;c<2;++c){up[c].configure(up32', 'for(int k=0;k<2*f;++k){down32[std::size_t(k)]=0.f;down32[down32.size()-1-std::size_t(k)]=0.f;}\n            for(int c=0;c<2;++c){up[c].configure(up32')
h.write_text(v);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),v.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
patch=''
for p in [header,api,test]:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(OUT/'dsp-lab'))))
(HERE/'dsp-lab.patch').write_text(patch)
c=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands=[]
for san in [False,True]:
 cmd=common+(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else [])+[str(test),'-o',str(OUT/('contracts-san' if san else 'contracts'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([cmd[-1]],check=True,capture_output=True)
cmd=common+['-DFATSTACK_FIR_BACKEND=2',*c['defines'],*c['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in c['objects']],'-o',str(OUT/'manual.dylib')];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[];bounds=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000);cap=np.load('/private/tmp/fatstack-r2-085/'+name+'-capture.npy');peak=float(np.max(np.abs(cap[:,:2])));gain=float(np.max(np.abs(cap[:,3])))
 for factor in [2,4,8]:
  n=np.arange(32*factor+1,dtype=float);t=n-16*factor;cut=.46/factor; taps=2*cut*np.sinc(2*cut*t)*(.42-.5*np.cos(2*np.pi*n/(32*factor))+.08*np.cos(4*np.pi*n/(32*factor)));taps/=sum(taps);up=(taps*factor).astype(np.float32);pr=up.copy();pr[:2*factor]=0;pr[-2*factor:]=0
  omit=max(sum(np.abs(up[p::factor].astype(float)-pr[p::factor])) for p in range(factor)); l1=max(sum(abs(up[p::factor])) for p in range(factor));downl1=float(sum(abs(taps.astype(np.float32).astype(float))))
  down=taps.astype(np.float32); dp=down.copy();dp[:2*factor]=0;dp[-2*factor:]=0
  downomit=float(sum(abs(down.astype(float)-dp.astype(float))))
  clipbound=1+2*2**-24
  realbound=clipbound*downomit*gain
  # gamma_66 covers separate multiply/add accumulation; additional clipper/output rounding remains a separately declared conservative allowance.
  u=2**-24;gamma=66*u/(1-66*u);roundallow=2*gamma*clipbound*downl1*gain+16*u*downl1*gain
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,str(factor)+'x');y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,str(factor)+'x');score=study.score(ref,y,48000)
  rows.append({'workload':name,'factor':factor,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':score,'trace':trace})
  bounds.append({'workload':name,'factor':factor,'limiter_input_peak':peak,'post_gain_max':gain,'omitted_decimator_l1':downomit,'assumed_postclip_bound':clipbound,'down_l1':downl1,'real_arithmetic_output_peak_bound':realbound,'conservative_float_allowance':roundallow,'observed_peak':float(np.max(abs(y.astype(float)-ref.astype(float)))),'certifies_minus45db_peak':bool(realbound+roundallow<10**(-45/20))})
 # Adversary retains complete startup+tail using same control mapping, large transient and strongest allowed wrapper Gain.
x=np.zeros((12288,2),np.float32);x[1024:8192,0]=1.5*np.cos(2*np.pi*22500*np.arange(7168)/48000);x[1024:8192,1]=-x[1024:8192,0];x[9000]=[8,-8]
for f in [2,4,8]:
 controls=(100,100,36);a,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,str(f)+'x');b,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,str(f)+'x');rows.append({'workload':'adverse_22500_impulse_gain36','factor':f,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':study.score(a,b,48000)})
r={'worker_id':'026','question':'Prune nonlinear decimation endpoints using actual memoryless clipper bound and adverse wrapper test','kind':'experiment','status':'implemented_and_tested','method':'Zero first/last2baseframes of DECIMATOR coefficients without renormalization or changing support/interpolator; reuse025 private shared exact-zero coefficient skip and001 APIs. Actual softClip finiteSaturates input and clamps knee to[0,1]; real tanh is bounded by1, magnitude FMA spans knee..1. Conditional Float bound B=1+2u depends on platform tanh staying within[-1,1], measured directed+sampled separately, not universal libm proof. Error<=maxgain*B*sumAbsOmittedDecimatorCoefficients plus ordered Float gamma allowance. This bounds postclip highrate samples, NOT final filtered output which can exceed1. Whole native AppleARM64 SDK wrapper001 comparison unchanged37callbacks, full stereo records. This is nonlinear decimation pruning, distinct025 interpolation pruning and prior fusedFIR pruning.','commands':commands,'scalar_results':{'cases':len(rows),'screen_passes':sum(z['metrics']['screen_pass'] for z in rows),'bound_records':len(bounds),'conservative_peak_budget_passes':sum(z['certifies_minus45db_peak'] for z in bounds),'observed_bound_violations':int(sum(z['observed_peak']>z['real_arithmetic_output_peak_bound']+z['conservative_float_allowance'] for z in bounds))},'cases':rows,'bounds':bounds,'hashes':{'recipe':sha256(Path(__file__)),'header':sha256(header),'candidate_header':sha256(h),'binary':sha256(OUT/'manual.dylib')},'candidate_paths':{'manual':str(OUT/'manual.dylib'),'stage':str(stage)},'conclusion':'See measured case pass/fail counts; fixed decimator pruning is not universally qualified. Conditional clipper-bound output budget is explicit. No CPU gain inferred; bestCMSIS/versionedwrapper integration not attempted.','limits':['No CPU/hardware/listening; sparse branch may be slower than CMSIS.','001wrapper baseline only; not integrated049/state/ceiling candidate.','Bound covers identical unpruned interpolator and clipper streams, including varying valid knee metadata, conditional on postclip B bound and ordered Float allowance; no bound assumes final output<=1.','Skipping zeroMAC changes nonfinite/overflow semantics; finite boundedcohort only, no productionqualification.','Only one fixed pruning policy, no blind sweep, no independent reference improvement claim.']}
write_json(HERE/'result.json',r);print(json.dumps(r['scalar_results']))
