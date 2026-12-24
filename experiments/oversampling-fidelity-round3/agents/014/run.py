import sys,json,ctypes,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms,db,harmonic_components
from dsp_lab import signals
H=Path(__file__).resolve().parent; ROOT=H.parents[3]; T=Path('/private/tmp/fatstack-r3-014'); P=json.loads((H/'PLAN.json').read_text())
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
cp=Path('/private/tmp/fatstack-r2-085/capture.dylib');rp=Path('/private/tmp/fatstack-r2-003/reference.dylib');cap=ctypes.CDLL(str(cp));ref=ctypes.CDLL(str(rp))
cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int];cap.postgain.restype=ctypes.c_float
ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
libs={s:Path('/private/tmp/fatstack-r3-guardband')/(s+'.dylib') for s in ('fixed','adaptive')};records={};rows=[];fails=[];contracts=[]
def reference(c,f):
 y=np.empty((len(c),2),np.float64);k=np.ascontiguousarray(c[:,2],np.float32)
 for ch in range(2):
  a=np.ascontiguousarray(c[:,ch]);b=np.empty(len(c));ref.reference(a,k,b,len(c),f,128,.49);y[:,ch]=b
 return (y*np.float32(cap.postgain())).astype(np.float32)
def aligned(y):return np.pad(y,((96,0),(0,0)))
def metrics(r,y):
 e=y.astype(float)-r;return {'rms':float(rms(e)),'rms_dbfs':db(rms(e)),'peak':float(abs(e).max())}
for hz in P['frequencies_hz']:
 for amp in P['amplitudes']:
  label=f'{hz:g}Hz_{amp:g}';n=P['signal_frames'];t=signals.time_axis(48000,n);x=np.zeros((P['preroll']+n+P['tail'],2),np.float32)
  x[512:512+n,0]=signals.tone(t,hz,amp);x[512:512+n,1]=amp*.73*np.sin(2*np.pi*hz*t+.37)
  c=np.empty((len(x),8));cap.capture(x,len(x),*P['controls'],c,0);assert np.all(c[:,3]==1)
  r=reference(c,32);rpad=np.pad(r,((0,96),(0,0)));records[label+'_input']=x;records[label+'_capture']=c;records[label+'_reference32']=r
  convergence=None
  if hz in P['convergence_cases_hz']:
   rr=reference(c,64);records[label+'_reference64']=rr;convergence=metrics(rr,r)
  ys={}
  for mode,lib in libs.items():
   for f in P['factors']:
    y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,128,P['controls'],str(f)+'x');ys[mode,f]=y;records[label+'_'+mode+str(f)]=y
  reconstructed=np.pad(c[:,4:6].astype(np.float32),((32,0),(0,0)))[:len(x)]
  exact=int(np.count_nonzero(reconstructed.view(np.uint32)!=ys['fixed',1].view(np.uint32)));contracts.append({'case':label,'observer_wrapper1x_unequal_words':exact});assert exact==0
  base=metrics(rpad,aligned(ys['fixed',1]))['rms']
  for (mode,f),y in ys.items():
   a=aligned(y);whole=metrics(rpad,a);raw=metrics(r,y);row={'case':label,'frequency_hz':hz,'input_peak':amp,'mode':mode,'factor_or_ceiling':f,'complete_analytical96':whole,'complete_raw':raw,'improvement_over1x_db':db(base/max(whole['rms'],1e-30)),'reference32_64':convergence,'channels':[]}
   for ch in range(2):
    kw=dict(start_frame=1664,stop_frame=5760,channel=ch);rc=harmonic_components(rpad,hz,48000,max_harmonics=64,**kw);ac=harmonic_components(a,hz,48000,max_harmonics=64,**kw)
    desired=[hz*k for k in range(1,len(rc)+1)];folds=sorted(set(round(abs(((k*hz+24000)%48000)-24000),9) for k in range(2,16) if k*hz>24000));folds=[v for v in folds if 0<v<24000 and all(abs(v-d)>1e-5 for d in desired)]
    fc=[]
    for freq in folds:
     z=harmonic_components(a-rpad,freq,48000,max_harmonics=1,**kw)[0];fc.append({'hz':freq,'residual_real':float(z.real),'residual_imag':float(z.imag)})
    row['channels'].append({'fundamental_gain_delta_db':db(abs(ac[0])/max(abs(rc[0]),1e-30)),'fundamental_phase_error_degrees':float(np.angle(ac[0]*np.conj(rc[0]),deg=True)),'desired_harmonic_hz':desired,'desired_complex_error_peak':abs(ac-rc).tolist(),'folded_witness_residual_energy':float(sum(v['residual_real']**2+v['residual_imag']**2 for v in fc)/2),'folded_witnesses':fc})
   rows.append(row)
   if whole['rms']>base*(1+1e-9):fails.append({'case':label,'mode':mode,'factor':f,'gate':'complete_aligned_RMS_no_worse_than1x','improvement_db':row['improvement_over1x_db']})
  print(label,[(q['mode'],q['factor_or_ceiling'],round(q['improvement_over1x_db'],2)) for q in rows[-8:]],flush=True)
with audio_workspace() as w:
 p=w/'records.npz';np.savez(p,**records);(T/'records.npz').write_bytes(p.read_bytes())
paths=[H/'run.py',H/'PLAN.json',cp,rp,*libs.values(),Path('/private/tmp/fatstack-stable-island-final/host'),T/'records.npz',Path(sys.executable),Path(study.__file__)]
import dsp_lab.metrics,dsp_lab.workspace,dsp_lab.provenance,dsp_lab.signals
paths += [Path(m.__file__) for m in [dsp_lab.metrics,dsp_lab.workspace,dsp_lab.provenance,dsp_lab.signals]]
paths += list(Path('/private/tmp/fatstack-r3-guardband/src').glob('*.h'))
paths += [ROOT/'experiments/oversampling-near1x-round2/agents/003/reference.cpp',ROOT/'experiments/oversampling-near1x-round2/agents/085/capture.cpp',ROOT/'experiments/adaptive-oversampling/host.cpp',ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/long-reference.json']
write_json(H/'result.json',{'worker_id':'014','question':P['question'],'kind':'fresh_factor_error_budget','status':'complete_with_retained_adverse_cases','method':P,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python '+str(H/'run.py')],'hashes':{str(p):sha256(p) for p in paths},'input_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in records.items() if k.endswith('_input')},'scalar_metrics':{'fresh_cases':len(contracts),'candidate_records':len(rows),'adverse_comparisons':len(fails),'worst_improvement_over1x_db':min(q['improvement_over1x_db'] for q in rows)},'cases':rows,'behavioral_contracts':contracts,'full_failures':fails,'conclusion':'Frequency-dependent response and folded witnesses are retained separately; aggregate attenuation cannot establish alias-only improvement. Adverse complete-record comparisons falsify a universal improvement certificate on this cohort.','limitations':['Captured-input clipper projection keeps upstream compressor/color/filter aliases; not whole-chain or hearing proof.','Long reference cutoff .49 attenuates Nyquist;20..24k comparisons remain target-sensitive and retained.','Stationary spectral region secondary; finite folded orders2..15 are witnesses, not complete alias power; upstream nonstationarity can leak.','No fitted delay/gain, complete raw stereo startup/tails retained; analytical96padding separately declared.','Native macOS correctness only; no CPU, devices, listening, production or pins.','Existing shared harmonic_components/provenance/signals/workspace reused; no generic mechanism added, so no shared API patch needed.'],'artifacts':{'runnable':str(H/'run.py'),'records':str(T/'records.npz')}})
