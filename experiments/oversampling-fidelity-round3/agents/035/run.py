from pathlib import Path
import sys,json,ctypes,subprocess
import numpy as np
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.cpp import get_include
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-035');plan=json.loads((A/'plan.json').read_text())
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
old=R/'experiments/oversampling-near1x-round2/agents/085/capture.cpp';s=old.read_text().replace('int automate){','int automate,int rate){').replace('core.prepare(48000,128)','core.prepare(rate,128)');(O/'capture.cpp').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r2-001/src','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-shared','-dynamiclib',str(O/'capture.cpp'),'-o',str(O/'capture.dylib')];subprocess.run(cmd,check=True,capture_output=True)
fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');cap=ctypes.CDLL(str(O/'capture.dylib'));cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int,ctypes.c_int];cap.postgain.restype=ctypes.c_float
refpath=Path('/private/tmp/fatstack-r2-003/reference.dylib');ref=ctypes.CDLL(str(refpath));ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
libs={m:Path('/private/tmp/fatstack-r3-guardband')/(m+'.dylib')for m in ['fixed','adaptive']};manifest=R/'experiments/oversampling-fidelity-round3/agents/076/manifest.json'
hashes={str(p):sha256(p)for p in [A/'plan.json',Path(__file__),O/'capture.cpp',O/'capture.dylib',refpath,manifest,*libs.values()]};raw={};inputs={}
for rate in plan['rates']:
 t=np.arange(plan['frames'])/rate;f1,f2=plan['frequencies'][str(rate)]
 for name,c in plan['cases'].items():
  chans=[]
  for ch in range(2):
   v=((1 if ch==0 else -1)*c['bias']+c['amplitudes'][0]*(1+c['amplitudes'][1]*np.sin(2*np.pi*1371.09375*t+.23+ch*.41))*np.sin(2*np.pi*f1*t+c['phase']+ch*.53))*(1 if ch==0 else .83)
   v[:1024]=0;v[6144:]=0
   if name=='onset':v[4096:6144]*=.3
   chans.append(v)
  inputs[f'{rate}_{name}']=np.column_stack(chans).astype('f4')
np.savez(O/'inputs.npz',**inputs);hashes['inputs']=sha256(O/'inputs.npz');write_json(A/'pre-output-hashes.json',hashes)
rows=[]
traces={}
def render(x,rate,factor,mode):
 y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=libs[mode]),x,rate,128,plan['controls'],factor);traces[key+'_'+mode+factor]=trace;return y
def project(y,rate,f,delay):
 ix=np.arange(3072,5632);return np.mean(y[ix,0]*np.exp(-2j*np.pi*f*(ix-delay)/rate))*(1 if f==0 else 2)
for key,x in inputs.items():
 rate=int(key.split('_')[0]);name=key.split('_',1)[1];n=len(x);capt=np.empty((n,8),'f8');cap.capture(x,n,*plan['controls'],capt,0,rate);raw[key+'_capture']=capt
 refs={}
 for factor in [64,128]:
  yy=[]
  for ch in range(2):
   src=np.ascontiguousarray(capt[:,ch]);k=np.ascontiguousarray(capt[:,2],dtype='f4');v=np.empty(n,'f8');ref.reference(src,k,v,n,factor,128,.49);yy.append(v)
  refs[factor]=(np.column_stack(yy).astype('f4')*np.float32(cap.postgain())).astype('f4');raw[key+'_ref'+str(factor)]=refs[factor]
 one=render(x,rate,'1x','fixed');raw[key+'_one']=one;observed=np.pad(capt[:,4:6].astype('f4'),((32,0),(0,0)))[:n]
 rr=refs[128];rrp=np.pad(rr,((0,96),(0,0)));base={'case':key,'unity_outputgain':bool(np.all(capt[:,3]==1)),'observed1x_exact':study.score(one,observed,rate),'captured_peak':float(abs(capt[:,:2]).max()),'knee_min':float(capt[:,2].min()),'crossing_samples':int(np.count_nonzero(abs(capt[:,:2])>capt[:,2:3])),'reference_convergence':study.score(rr,refs[64],rate),'one_raw':study.score(rr,one,rate),'one_analytical96':study.score(rrp,np.pad(one,((96,0),(0,0))),rate),'candidates':[]}
 for factor in ['2x','4x','8x']:
  ys={m:render(x,rate,factor,m)for m in libs}
  for mode,y in ys.items():
   raw[key+'_'+mode+factor]=y;secondary=[];f1=plan['frequencies'][str(rate)][0]
   for label,f in [('desired_dc',0),('desired_difference',1371.09375),('folded_2f1',abs(2*f1-rate))]:
    a=project(rr,rate,f,128);b=project(y,rate,f,32);gain=float(20*np.log10(max(abs(b),1e-30)/max(abs(a),1e-30)));phase=float(np.angle(b/a))if abs(a)>1e-20 else None
    secondary.append({'component':label,'hz':f,'reference_magnitude':float(abs(a)),'candidate_magnitude':float(abs(b)),'complex_error':float(abs(a-b)),'gain_error_db':gain,'phase_error_rad':phase,'gate_applicable':bool(label=='desired_difference' and name in ['two_tone','onset'] and abs(a)>1e-6),'pass':bool(abs(gain)<=.1 and phase is not None and abs(phase)<=.01)})
   base['candidates'].append({'mode':mode,'factor':factor,'raw':study.score(rr,y,rate),'analytical96':study.score(rrp,np.pad(y,((96,0),(0,0))),rate),'secondary':secondary})
  base.setdefault('adaptive_vs_own_fixed',{})[factor]=study.score(ys['fixed'],ys['adaptive'],rate)
 rows.append(base);print(key,'cross',base['crossing_samples'],flush=True)
with audio_workspace()as tmp:
 p=tmp/'records.npz';np.savez(p,**raw);(O/'records.npz').write_bytes(p.read_bytes())
hashes['records']=sha256(O/'records.npz');hashes['076_after']=sha256(manifest);hashes['shared_headers']={str(p):sha256(p)for p in Path(get_include()).rglob('*.hpp')};failures=[]
for r in rows:
 for label in ['observed1x_exact','reference_convergence']:
  if (r[label]['unequal_float_words']!=0 if label=='observed1x_exact' else not r[label]['screen_pass']):failures.append({'case':r['case'],'gate':label,'metrics':r[label]})
 for c in r['candidates']:
  if not c['analytical96']['screen_pass']:failures.append({'case':r['case'],'mode':c['mode'],'factor':c['factor'],'gate':'primary_analytical96','metrics':c['analytical96']})
  for s in c['secondary']:
   if s['gate_applicable'] and not s['pass']:failures.append({'case':r['case'],'mode':c['mode'],'factor':c['factor'],'gate':'desired_lowband','metrics':s})
res={'worker_id':'035','question':plan['freshness'],'kind':'fresh_falsification','status':'complete','method':plan,'commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],'hashes':hashes,'selection_traces':traces,'scalar_metrics':rows,'full_failures':failures,'conclusion':'Complete raw and analytical-delay results retain all primary failures; desired lowband IMD must not be dismissed as hearing-edge behavior. Candidate HF attenuation can change desired lowband products. See per-case secondary component magnitudes and gate results; no alias-exclusive interpretation.','limitations':['Reference uses captured prior001 upstream limiter streams; exact1x reconstruction gates retained and required before interpretation.','Observer rate argument is the sole source amendment; no production or shared changes.','Clipper-only projection leaves upstream aliases intact; convergence and nearNyquist droop limits remain.','Stationary projections have finite-window leakage and are secondary; onset secondary window spans amplitude change and is not purely stationary.','No audibility, wholechain, CPU, listening, hardware or production qualification.'],'runnable_artifact':str(Path(__file__)),'raw_records':str(O/'records.npz')};write_json(A/'result.json',res);print('failures',len(failures))
