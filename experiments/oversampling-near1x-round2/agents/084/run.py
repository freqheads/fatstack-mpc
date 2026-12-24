from pathlib import Path
import ctypes,json,sys,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-084');P.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
lib=Path('/private/tmp/fatstack-r2-003/reference.dylib');dll=ctypes.CDLL(str(lib));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dll.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
def render(x,k,f,s=128,c=.49):
 y=np.empty_like(x);dll.reference(np.ascontiguousarray(x,np.float64),np.ascontiguousarray(k,np.float32),y,len(x),f,s,c);return y.astype(np.float32)
def score(a,b):return study.score(np.ascontiguousarray(a,np.float32),np.ascontiguousarray(b,np.float32),48000)
N=4096;t=signals.time_axis(48000,N);rows=[];captures={};knees={}
for name in ['smooth_knee_burst','step_knee_burst','alternating_knee_hot','stereo_impulse_wake']:
 x=signals.normal_noise(.45,N,seed=2084)+signals.tone(t,11921,1.3)
 x[:257]=0;x[-769:]=0
 if name=='smooth_knee_burst':k=.6+.3*np.sin(2*np.pi*73*t)
 elif name=='step_knee_burst':k=np.where(np.arange(N)%257<129,.05,.98)
 elif name=='alternating_knee_hot':k=np.where(np.arange(N)%2,.01,.99)
 else:
  x[:]=0;x[[0,257,1333,3327]]=[1.6,-2,4,-3];k=np.where(np.arange(N)%1031<500,.1,.95)
 x=np.column_stack([x,-.731*np.roll(x,17)]);a=[];b=[];old=[]
 for ch in range(2):
  kk=np.roll(k,ch*7).astype(np.float32);a.append(render(x[:,ch],kk,64));b.append(render(x[:,ch],kk,128));old.append(render(x[:,ch],kk,64,32,.46))
 a=np.column_stack(a);b=np.column_stack(b);old=np.column_stack(old)
 row={'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'knee_sha256':hashlib.sha256(k.astype(np.float32).tobytes()).hexdigest(),'long64_vs128':score(b,a),'raw_old32_vs_long128':score(b,old),'analytical96frame_old_vs_long':score(np.pad(b,((0,96),(0,0))),np.pad(old,((96,0),(0,0)))),'finite_words':int(np.isfinite(b).sum()),'total_words':int(b.size)};rows.append(row);captures[name+'_input']=x;captures[name+'_long64']=a;captures[name+'_long128']=b;captures[name+'_old32']=old;captures[name+'_knees']=k.astype(np.float32)
np.savez(P/'complete-records.npz',**captures)
# Independent constant-input analytic metadata phase test: every interpolated input
# is exactly zero, so any knee schedule must output signed zero; sentinel knees
# alternating with impulses test delayed-metadata sensitivity separately above.
z=np.zeros(N);k=np.where(np.arange(N)%2,.01,.99).astype(np.float32);zero=render(z,k,128)
result={'worker_id':'084','question':'Long-reference full transient/dynamic-knee convergence','kind':'experiment','status':'completed','method':'Reused003private offline reference and DSP Lab signals/metrics/provenance; four fresh4096frame stereo records with startup/impulses/noise/step-smooth-alternatingknees/tails; raw complete outputs retained locally. No generic mechanism added. Both sides support128/cutoff.49; original32/.46 differences retained raw and analytical96frame zero-padding separately.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'reference':sha256(lib),'reference_source':sha256(ROOT/'experiments/oversampling-near1x-round2/agents/003/reference.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'raw_records':sha256(P/'complete-records.npz')},'scalar_results':rows,'metadata_zero_input_exact':bool(np.all(zero==0)),'candidate_path':None,'raw_records':str(P/'complete-records.npz'),'conclusion':'See retained pass/failure results; convergence is bounded self-consistency, not independent variable-knee correctness or full-plugin fidelity.','limits':['Native AppleARM64 clipper-only, no actual MPC/listening/CPU.','ActualCPUinput limiter captures085 not available at start; independent fresh dynamic cohort tested instead.','Dynamic metadata interpolation convention inherited003 and not independently proven by64/128 equality; zero-input invariant is weak negative test.','Reference128frame delay remains offline; product stays32.','No shared package/header modifications required; existing DSP Lab primitives reused.']}
write_json(A/'result.json',result)
print(json.dumps({'passes':sum(r['long64_vs128']['screen_pass'] for r in rows),'cases':len(rows),'rows':[(r['name'],r['long64_vs128']['residual_rms_dbfs'],r['long64_vs128']['residual_peak_dbfs'],r['long64_vs128']['screen_pass']) for r in rows],'zero':result['metadata_zero_input_exact']}))
