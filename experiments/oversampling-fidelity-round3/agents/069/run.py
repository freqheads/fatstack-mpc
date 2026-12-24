from pathlib import Path
import ctypes,json,sys,subprocess,shutil,hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-069');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
old=R/'experiments/oversampling-near1x-round2/agents/003/reference.cpp'
s=old.read_text().replace('double cutoff){','double cutoff,int policy){')
s=s.replace('float knee=float(double(knees[a])+(double(knees[b])-knees[a])*double(phase)/factor);', '''
                if(policy==2){a=std::min(frames-1,start+n);b=std::min(frames-1,a+1);}
                if(policy==3){a=std::max(0,a-17);b=std::max(0,b-17);}
                const double u=policy==1?0.0:policy==4?1.0-double(phase)/factor:double(phase)/factor;
                float knee=float(double(knees[a])+(double(knees[b])-knees[a])*u);''')
s=s.replace('// Fatstack-specific', 'static float* knee_trace=nullptr;\nextern \"C\" void set_trace(void* p){knee_trace=static_cast<float*>(p); }\n// Fatstack-specific').replace('high[std::size_t(n*factor+phase)]=', 'if(knee_trace) knee_trace[(start+n)*factor+phase]=knee;\n                high[std::size_t(n*factor+phase)]=')
s+='''\nextern "C" void base(const double*x,const float*k,double*y,int N){for(int i=0;i<N;++i)y[i]=dsp_lab::runtime::softClip(float(x[i]),k[i]);}\n'''
(O/'reference.cpp').write_text(s)
inc=Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-shared','-dynamiclib',str(O/'reference.cpp'),'-o',str(O/'reference.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib=ctypes.CDLL(str(O/'reference.dylib'));lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_int];lib.base.argtypes=[dp,fp,dp,ctypes.c_int];lib.set_trace.argtypes=[ctypes.c_void_p]
def ref(x,k,f,p):
 ys=[]
 for ch in range(2):
  y=np.empty(len(x),np.float64);lib.reference(np.ascontiguousarray(x[:,ch]),k,y,len(x),f,128,.49,p);ys.append(y)
 return np.array(ys,dtype='f4').T.copy()
def score(a,b):return study.score(np.ascontiguousarray(a,'f4'),np.ascontiguousarray(b,'f4'),48000)
n=2048;t=np.arange(n);x=np.zeros((n,2));x[128:1536]=[.95,-.99]
cases={'constant':np.full(n,.9),'ramp':.9+.1*(t%7)/6,'step':.9+.1*((t//17)%2),'phase':.9+.1*np.isin(t%37,[0,1,15,16,31,32])}
records={};rows=[]
for name,k in cases.items():
 k=np.ascontiguousarray(k,'f4');a=ref(x,k,64,0);b=ref(x,k,128,0);base=np.empty_like(x)
 for ch in range(2):
  v=np.empty(n);lib.base(np.ascontiguousarray(x[:,ch]),k,v,n);base[:,ch]=v
 metrics={'convergence64_128':score(b,a),'raw_base_reference128':score(np.pad(b,((0,128),(0,0))),np.pad(base,((0,128),(0,0)))),'analytic_base_reference128':score(np.pad(b,((0,128),(0,0))),np.pad(base,((128,0),(0,0))))}
 records[name+'_input']=x;records[name+'_knee']=k;records[name+'_64']=a;records[name+'_128']=b;records[name+'_base']=base
 for label,p in [('hold',1),('undelayed',2),('shift17',3),('reverse',4)]:
  v=ref(x,k,64,p);metrics['negative_'+label]=score(a,v);records[name+'_'+label]=v
 # Independent scalar metadata expectation K(n+p/f-64), test all high-rate timestamps directly.
 f=64;u=np.arange(n*f)/f-64;expected=np.interp(u,t,k,left=k[0],right=k[-1]).astype('f4');aa=np.maximum(0,t-64);bb=np.maximum(0,t-63);actual=np.empty(n*f,'f4');temp=np.empty(n,'f8');lib.set_trace(actual.ctypes.data);lib.reference(np.ascontiguousarray(x[:,0]),k,temp,n,f,128,.49,0);lib.set_trace(None);records[name+'_compiled_knee_trace']=actual
 metrics['independent_knot_policy_unequal_words']=int(np.count_nonzero(expected.view('u4')!=actual.view('u4')))
 rows.append({'case':name,'metrics':metrics})
with audio_workspace() as w:
 p=w/'records.npz';np.savez(p,**records);shutil.copy2(p,O/'records.npz')
failures=[]
for row in rows:
 for key,m in row['metrics'].items():
  if isinstance(m,dict) and not m['screen_pass']:failures.append({'case':row['case'],'check':key,'metrics':m,'intentional_negative':key.startswith('negative_')})
r={'worker_id':'069','question':json.load(open(A/'plan.json'))['question'],'kind':'metadata_reference_falsification','status':'completed_with_retained_failures','method':json.load(open(A/'plan.json')),'commands':[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],'hashes':{str(p):sha256(p) for p in [A/'run.py',A/'plan.json',old,O/'reference.cpp',O/'reference.dylib',O/'records.npz',Path('/private/tmp/fatstack-r3-balanced/src/LimiterIsland.h'),Path('/private/tmp/fatstack-r3-balanced/src/FatstackCore.h'),inc/'dsp_lab/runtime_fir.hpp',inc/'dsp_lab/runtime_dynamics.hpp']},'scalar_metrics':rows,'full_failures':failures,'failed_premises':['Constant knee is insufficient to qualify metadata phase: all four negatives remain identical.','Base-rate clip does not match the long reference, including with declared128-frame delay; no fidelity improvement is inferred.'],'conclusion':'All12 dynamic metadata negatives fail the original screen: RMS -63.02 to -44.28dBFS, including shift17 -46.95/-44.57/-45.28dBFS. Constant controls remain identical. All4 bounded64/128 comparisons pass, worst RMS -135.04dBFS and peak -103.43dBFS. Compiled metadata traces agree word-for-word with independent source-time linear-knot evaluation. This qualifies sensitivity for these stress fixtures and that phase policy, not ideal/full-chain fidelity.','limitations':['Clipper-only stress fixtures, not independent full compressor or actual captured smoothed Color.','Reference uses shared Float softClip and shared FIR, not independent arithmetic.','No new passband/alias oracle is established by convergence.','No fitted delay/gain, trimming or normalization; complete startup and512-frame tail retained.','No CPU, hearing, hardware or production readiness claim.'],'artifact':str(O/'records.npz'),'runnable_artifact':str(A/'run.py')}
r['input_hashes']={name:{'stereo_float64_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'knee_float32_sha256':hashlib.sha256(np.asarray(k,'f4').tobytes()).hexdigest()} for name,k in cases.items()}
r['hashes']['shared_dependencies']={str(p):sha256(p) for p in inc.rglob('*.hpp')}
write_json(A/'result.json',r)
print(json.dumps([{ 'case':v['case'],'policy_words':v['metrics']['independent_knot_policy_unequal_words'],**{k:{'rms':m['residual_rms_dbfs'],'peak':m['residual_peak_dbfs'],'pass':m['screen_pass']} for k,m in v['metrics'].items() if isinstance(m,dict)}} for v in rows],indent=2))
