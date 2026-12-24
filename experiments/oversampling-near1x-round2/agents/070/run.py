"""New constant-knee stereo adversaries; existing residual candidates, no timing."""
from pathlib import Path
import ctypes,sys,json
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-070');P.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
f=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');d=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
paths={'002':'/private/tmp/fatstack-r2-002/diagnostic.dylib','019':'/private/tmp/fatstack-r2-019/residual.dylib','003':'/private/tmp/fatstack-r2-003/reference.dylib'}
libs={k:ctypes.CDLL(v) for k,v in paths.items()}
libs['002'].probe.argtypes=[d,d,ctypes.c_int,ctypes.c_int]
libs['019'].residual.argtypes=[f,f,ctypes.c_int,ctypes.c_float,f];libs['019'].base.argtypes=[f,f,ctypes.c_int,ctypes.c_float]
libs['003'].reference.argtypes=[d,f,d,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
N=8192;rate=48000;t=signals.time_axis(rate,N);k=.7
def tone(h,a,phase=0):return a*np.sin(2*np.pi*h*t+phase)
v=tone(11837.17,.93)+tone(17341.31,.86)
w=tone(15101.73,.91)+tone(21137.19,.88,.41)
flip=np.where(np.arange(N)<N//2,1.,-1.)
cases={'inharmonic_two_tone':signals.stereo(v,-.73*v),'stereo_IMD':signals.stereo(v,w),'phase_reversal':signals.stereo(v*flip,-v*np.roll(flip,73))}
def render(x,kind,factor=128):
 y=np.empty_like(x);stats=[]
 for c in range(2):
  q=np.ascontiguousarray(x[:,c]);out=np.empty(N,np.float32)
  if kind=='019':
   st=np.zeros(2,np.float32);libs[kind].residual(q,out,N,k,st);stats.append(st.tolist())
  elif kind=='base':libs['019'].base(q,out,N,k)
  else:
   z=np.empty(N,np.float64)
   if kind=='002':libs[kind].probe(q.astype(np.float64),z,N,8)
   else:libs['003'].reference(q.astype(np.float64),np.full(N,k,np.float32),z,N,factor,128 if kind=='003' else 32,.49 if kind=='003' else .46)
   out=z.astype(np.float32)
  y[:,c]=out
 return y,stats
def pad(x,n):return np.pad(x,((n,0),(0,0)))
rows=[];raw={}
for name,x in cases.items():
 x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0
 hi,_=render(x,'003');h64,_=render(x,'003',64);old,_=render(x,'old',8);base,_=render(x,'base')
 # Primary reference comparison has explicit128-base vs32-candidate delay, zero padding only.
 row={'name':name,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'reference64_vs128':study.score(hi,h64,rate),'base1_vs_reference_analytical128pad':study.score(np.pad(hi,((0,128),(0,0))),pad(base,128),rate),'candidates':{}}
 for kind in ['002','019']:
  y,st=render(x,kind)
  row['candidates'][kind]={'old8_preservation':study.score(old,y,rate),'independent_reference_analytical96pad':study.score(np.pad(hi,((0,96),(0,0))),pad(y,96),rate),'raw_uncompensated_reference':study.score(hi,y,rate),'peak':float(np.max(np.abs(y))),'highrate_stats':st}
  raw[name+'_'+kind]=y
 row['reference_peak']=float(np.max(np.abs(hi)));rows.append(row);raw[name+'_input']=x;raw[name+'_reference']=hi
np.savez(P/'records.npz',**raw)
result={'worker_id':'070','question':'Residual002/019 new inharmonic two-tone, stereo IMD and abrupt phase reversal adversaries versus independent003 reference','kind':'replication','status':'measured_no_promotion','method':'Existing native AppleARM64 isolated constant-knee clipper binaries; genuine distinct stereo channels and complete8192-frame records including512 startup and1024 silence-tail. Selected changed flat-linear residual target is intentional redesign; old8 preservation screens retained. Reference latency128, candidate32: analytical96 leading/trailing zero padding, no fit/sample deletion/normalization. No CPU clocks.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'libraries':{k:sha256(Path(v)) for k,v in paths.items()},'records':sha256(P/'records.npz'),'source002':sha256(Path('/private/tmp/fatstack-r2-002/diagnostic.cpp')),'source019':sha256(A.parent/'019/adapter.cpp'),'source003':sha256(A.parent/'003/reference.cpp'),'prior002':sha256(A.parent/'002/result.json'),'prior019':sha256(A.parent/'019/result.json')},'scalar_results':rows,'conclusion':'See measured summaries; prior HF failures remain. These new diagnostic challenges cannot qualify full-wrapper fidelity or adaptation.','limits':['Isolated clipper only; independent channel state, constant knee .7. No full-wrapper control/compressor/state/ceilings integration.','Independent003 finite reference still has near-Nyquist passband bias; retain64/128 convergence failures.','No CPU/hardware/listening/character claim; noncarrier IMD includes intended nonlinear products. No new algorithm or generic code introduced.']}
write_json(A/'result.json',result)
print(json.dumps([{'name':r['name'],'converges':r['reference64_vs128']['screen_pass'],'base_rms':r['base1_vs_reference_analytical128pad']['residual_rms_dbfs'],'candidates':{k:{'old8_pass':v['old8_preservation']['screen_pass'],'ref_rms':v['independent_reference_analytical96pad']['residual_rms_dbfs'],'peak':v['peak']}for k,v in r['candidates'].items()}} for r in rows]))
