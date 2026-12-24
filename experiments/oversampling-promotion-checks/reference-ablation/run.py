"""Fatstack clipper-reference diagnosis: FIR response vs static/dynamic nonlinearity."""
import ctypes,datetime,hashlib,json,sys,subprocess
from pathlib import Path
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
from scipy.signal import periodogram
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-promotion-reference-ablation')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not (A/'PLAN.json').exists() and not T.exists(),'Fresh stage required'
T.mkdir()
names=['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated']
paths={n:Path('/private/tmp/fatstack-r2-085')/(n+'-capture.npy')for n in names}
original=json.loads((R/'experiments/oversampling-efficiency-round4/agents/045/result.json').read_text())
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r4-045/dsp-lab/src/dsp_lab/include','-dynamiclib',str(A/'reference.cpp'),'-o',str(T/'reference.dylib')]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Localize persistent support-convergence error to linear FIR, static clipper, or variable-knee path. Then independently test factor convergence at fixed support512.',cases=names,modes={'dynamic':0,'static95':1,'linear':2},support_panel=dict(factor=8,supports=[128,256,512]),factor_panel=dict(mode='dynamic',support=512,factors=[8,16,32]),continuation='1536 exact zero preclip frames with held final captured knee; actual FIR drain. No original captured sample removed.',alignment='Declared support differences only, through leading zeros and shortening only extra known-zero continuation. No fit/normalization.',scores='Unchanged full-record study.score engineering screen; FFT residual band fractions and peak location are diagnostic only.',limits=['Observer streams retain upstream aliases; no full-chain, CPU, hardware or hearing claim.','Linear/static ablations deliberately change reference law, for diagnosis only.','Fixed original cutoff .49 and Float clip law retained.'],locks=dict(runner=sha256(A/'run.py'),source=sha256(A/'reference.cpp'),inputs={n:sha256(p)for n,p in paths.items()},headers={str(p):sha256(p) for p in Path('/private/tmp/fatstack-r4-045/dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')},score=sha256(Path(study.__file__))),command=cmd)
write_json(A/'PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'PLAN.json'),support=[],factor=[],identity=[])
try:
 q=subprocess.run(cmd,capture_output=True,text=True);result['build']=dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr);assert q.returncode==0,q.stderr
 lib=ctypes.CDLL(str(T/'reference.dylib'));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_int];lib.reference.restype=None
 base=ctypes.CDLL('/private/tmp/fatstack-r4-045/reference.dylib');base.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double];base.reference.restype=None
 cap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');cap.postgain.restype=ctypes.c_float;post=np.float32(cap.postgain())
 def render(c,support,factor,mode,extra=1536,legacy=False):
  length=len(c)+extra;k=np.ascontiguousarray(np.pad(c[:,2],(0,extra),mode='edge'),np.float32);y=np.empty((length,2))
  for ch in range(2):
   x=np.ascontiguousarray(np.pad(c[:,ch],(0,extra)),np.float64);o=np.empty(length)
   if legacy:base.reference(x,k,o,length,factor,support,.49)
   else:lib.reference(x,k,o,length,factor,support,.49,mode)
   y[:,ch]=o
  return(y*post).astype(np.float32)
 def summarize(a,b):
  d=a.astype(float)-b.astype(float);f,p=periodogram(d,fs=48000,axis=0,window='boxcar',detrend=False,scaling='spectrum');power=p.sum(axis=1);total=power.sum()
  return dict(metrics=study.score(a,b,48000),peak_frame=int(np.argmax(np.max(np.abs(d),axis=1))),residual_power_fraction_above_20k=float(power[f>=20000].sum()/total)if total else 0,residual_power_fraction_above_22k=float(power[f>=22000].sum()/total)if total else 0,reference_sha256=hashlib.sha256(a.tobytes()).hexdigest(),candidate_sha256=hashlib.sha256(b.tobytes()).hexdigest())
 for name,path in paths.items():
  c=np.load(path);outputs={}
  original_a=render(c,128,8,0,extra=0,legacy=True);new=render(c,128,8,0,extra=0);assert np.array_equal(original_a.view(np.uint32),new.view(np.uint32));result['identity'].append(dict(case=name,word_exact=True))
  for label,mode in plan['modes'].items():
   ys={s:render(c,s,8,mode)for s in [128,256,512]}
   for lo,hi in [(128,256),(256,512)]:
    delta=hi-lo;a=ys[hi];b=np.pad(ys[lo][:-delta],((delta,0),(0,0)))
    result['support'].append(dict(case=name,mode=label,short=lo,long=hi,**summarize(a,b)))
   if mode==0:outputs[8]=ys[512]
  for f in [16,32]:outputs[f]=render(c,512,f,0)
  for lo,hi in [(8,16),(16,32)]:result['factor'].append(dict(case=name,low_factor=lo,high_factor=hi,**summarize(outputs[hi],outputs[lo])))
  write_json(A/'result.json',result)
  print(name,'support',[(r['mode'],r['short'],round(r['metrics']['residual_rms_dbfs'],2),round(r['residual_power_fraction_above_20k'],3))for r in result['support']if r['case']==name],'factor',[(r['low_factor'],round(r['metrics']['residual_rms_dbfs'],2),r['metrics']['screen_pass'])for r in result['factor']if r['case']==name],flush=True)
 result['binary_sha256']=sha256(T/'reference.dylib');result['status']='complete_diagnostic_only'
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'result.json',result)
