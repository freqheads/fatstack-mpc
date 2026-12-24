from pathlib import Path
import ctypes,json,subprocess,hashlib,shutil
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-075');O.mkdir(exist_ok=True)
old=R/'experiments/oversampling-near1x-round2/agents/003/reference.cpp'
inc=Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include')
plan={'question':'Separate Float clipping arithmetic and final rounding from higher-rate convergence and changed FIR response.','frozen_before_probe':True,'fixtures':'2048 stereo frames,128 startup,active through1535,512 tail; reused069 phase/DC stress plus deterministic two-tone and signed impulse','rates':[64,128],'support':128,'cutoffs':[.49,.45],'modes':{'0':'existing Float clip, final Float output','1':'existing Float clip, retain double output','2':'independently expressed shifted/scaled double tanh, retain double output; same Float knee knots'},'declared_delay':128,'screen':'Existing RMS<=-70dBFS peak<=-45dBFS worst10ms<=-55dBFS SNR>=60 unless reference<=-80. No tolerance changes.','scope':'Finite clipper only; identical F64 shared FIR across arithmetic modes; no independent FIR oracle or upstream compressor.'}
write_json(A/'plan.json',plan)
s=old.read_text().replace('double cutoff){','double cutoff,int mode){')
s=s.replace('// Fatstack-specific','''// Plugin-specific finite curve, independently expressed in double.
static double actualDouble(double x,double knee){
 double a=std::abs(x); if(a<knee)return x;
 double span=1.-knee; if(span<=0)return std::clamp(x,-1.,1.);
 return std::copysign(std::fma(std::tanh((a-knee)/span),span,knee),x);
}
// Fatstack-specific''')
s=s.replace('dsp_lab::runtime::softClip(float(high[std::size_t(n*factor+phase)]),knee)','(mode==2?actualDouble(high[std::size_t(n*factor+phase)],double(knee)):double(dsp_lab::runtime::softClip(float(high[std::size_t(n*factor+phase)]),knee)))')
s=s.replace('output[start+n]=float(low[std::size_t(n)]);','output[start+n]=mode==0?double(float(low[std::size_t(n)])):low[std::size_t(n)];')
(O/'reference.cpp').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-shared','-dynamiclib',str(O/'reference.cpp'),'-o',str(O/'reference.dylib')]
b=subprocess.run(cmd,capture_output=True,text=True);(O/'build.stdout').write_text(b.stdout);(O/'build.stderr').write_text(b.stderr);b.check_returncode()
lib=ctypes.CDLL(str(O/'reference.dylib'));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_int]
# Use shared metric API via the existing study adapter, preserving double arrays.
import sys
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=2048;t=np.arange(n);gate=(t>=128)&(t<1536)
x=np.zeros((n,2));x[gate]=[.95,-.99]
k=np.asarray(.9+.1*np.isin(t%37,[0,1,15,16,31,32]),'f4')
fixtures={'phase_stress':(x,k)}
x=np.column_stack([.7*np.sin(2*np.pi*997*t/48000)+.55*np.sin(2*np.pi*17321*t/48000),.6*np.sin(2*np.pi*7001*t/48000)-.65*np.sin(2*np.pi*19003*t/48000)])*gate[:,None]
fixtures['two_tone']=(x,np.full(n,.93,'f4'))
x=np.zeros((n,2));x[128]=[2.,-1.7];x[129]=[-1.9,1.5];fixtures['signed_impulse']=(x,np.full(n,.9,'f4'))
def render(x,k,f,c,m):
 y=np.empty_like(x)
 for ch in range(2):
  a=np.ascontiguousarray(x[:,ch]);z=np.empty(n);lib.reference(a,k,z,n,f,128,c,m);y[:,ch]=z
 return y
rows=[];records={};failures=[]
for name,(x,k) in fixtures.items():
 records[name+'_input']=x;records[name+'_knees']=k
 out={}
 for f,c,m in [(64,.49,0),(64,.49,1),(64,.49,2),(128,.49,0),(128,.49,1),(128,.49,2),(64,.45,2)]:
  key=f'{f}_{c}_{m}';out[key]=render(x,k,f,c,m);records[name+'_'+key]=out[key]
 pairs={'final_rounding_64':('64_0.49_1','64_0.49_0'),'clip_arithmetic_64':('64_0.49_2','64_0.49_1'),'clip_arithmetic_128':('128_0.49_2','128_0.49_1'),'convergence_float_64_128':('128_0.49_1','64_0.49_1'),'convergence_double_64_128':('128_0.49_2','64_0.49_2'),'changed_filter_double_64':('64_0.49_2','64_0.45_2')}
 metrics={}
 for label,(a,b) in pairs.items():
  q=study.score(out[a],out[b],48000);metrics[label]=q
  if not q['screen_pass']:failures.append({'case':name,'comparison':label,'metrics':q,'meaning':'Intentional response-change witness; not an arithmetic failure' if label.startswith('changed_filter') else 'Retained screen failure'})
 rows.append({'case':name,'metrics':metrics})
with audio_workspace() as w:
 p=w/'records.npz';np.savez(p,**records);shutil.copy2(p,O/'records.npz')
# Exact replication of existing069 shared-Float outputs, no downcast in new metrics.
prior=np.load('/private/tmp/fatstack-r3-069/records.npz');replication={}
for f in [64,128]:
 a=records[f'phase_stress_{f}_0.49_0'];b=prior[f'phase_{f}'].astype('f8');replication[str(f)]={'max_abs':float(np.max(np.abs(a-b))),'unequal_samples':int(np.count_nonzero(a!=b))}
paths=[A/'run.py',A/'plan.json',old,O/'reference.cpp',O/'reference.dylib',O/'records.npz',inc/'dsp_lab/runtime_fir.hpp',inc/'dsp_lab/runtime_dynamics.hpp',R/'experiments/oversampling-fidelity-round3/agents/069/result.json',R/'experiments/oversampling-fidelity-round3/agents/070/result.json']
result={'worker_id':'075','question':plan['question'],'kind':'bounded_arithmetic_vs_filter_reference_probe','status':'completed_with_retained_filter_response_failures','method':plan,'commands':[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],'hashes':{str(p):sha256(p) for p in paths},'input_hashes':{name:{'input':hashlib.sha256(x.tobytes()).hexdigest(),'knees':hashlib.sha256(k.tobytes()).hexdigest()} for name,(x,k) in fixtures.items()},'scalar_metrics':rows,'existing069_replication':replication,'full_failures':failures,'conclusion':'See README for measured interpretation. Float and double use identical F64 filtering, while filter-response change is measured independently.','limitations':['Only three finite 48k clipper fixtures, not all signal levels/rates or production wrapper.','Double std::tanh is not arbitrary precision; shared FIR coefficients/design cannot validate themselves.','Knee knots and phase interpolation remain Float intentionally to isolate clipping arithmetic, not ideal continuous automation.','069 and070 remain limited: this does not solve upstream clocks or qualify full-chain reference.','Cutoff .45 is a deliberate sensitivity negative control, not a proposed product filter.','No fitted gain/delay, trimming, normalization, CPU, hearing, MPC or production claims.'],'runnable_artifact':str(A/'run.py'),'artifact':str(O/'records.npz')}
result['shared_dependency_hashes']={str(q):sha256(q) for q in inc.rglob('*.hpp')}
result['hashes'][str(A/'README.md')]=sha256(A/'README.md')
result['hashes'][str(R/'experiments/adaptive-oversampling/run_study.py')]=sha256(R/'experiments/adaptive-oversampling/run_study.py')
write_json(A/'result.json',result)
print(json.dumps({'replication':replication,'rows':[{ 'case':r['case'],'metrics':{k:{'rms':v['residual_rms_dbfs'],'peak':v['residual_peak_dbfs'],'pass':v['screen_pass']} for k,v in r['metrics'].items()}} for r in rows]},indent=2))
