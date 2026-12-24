import sys,json
from pathlib import Path
import numpy as np
import scipy
from scipy.signal import freqz,upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-015/dsp-lab/src')
from dsp_lab.frequency_sampling import prewarped_frequency_fir
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-015')
plan=json.loads((HERE/'PLAN.json').read_text());pairs={};rows=[];failures=[]
f=np.unique(np.r_[np.linspace(0,4,131073),20/48,28/48]);pb=f<=20/48;sb=f>=28/48
for exponent in plan['exponents']:
 nu=nd=257; key=f'warp_{exponent}';u=prewarped_frequency_fir(257,384000,20000,28000,exponent=exponent).astype(np.float32);d=u.copy();pairs[key]=(u,d)
 H=[freqz(h.astype(float),worN=2*np.pi*f/8)[1] for h in (u,d)]
 db=[20*np.log10(np.maximum(abs(h),1e-30)) for h in H]
 row={'allocation':key,'individual_passband_max_abs_db':float(max(abs(v[pb]).max() for v in db)),'product_passband_max_abs_db':float(abs(db[0][pb]+db[1][pb]).max()),'individual_stopband_max_db':float(max(v[sb].max() for v in db)),'quantized_phase_sum_error':float(max(abs(h[r::8].astype(float).sum()*8-1) for h in (u,d) for r in range(8))),'quantized_dc_error':float(abs(u.astype(float).sum()-1)),'delay_frames':(nu+nd-2)/16,'up_stop_db':float(db[0][sb].max()),'down_stop_db':float(db[1][sb].max()),'old_stop24k_max_db':float(max(v[f>=.5].max() for v in db)),'up_image_mean_square':float(np.mean(abs(H[0][sb])**2)),'down_alias_mean_square':float(np.mean(abs(H[1][sb])**2))}
 rows.append(row)
 for k,lim in plan['criteria'].items():
  if (row[k]!=lim if k=='delay_frames' else row[k]>lim): failures.append({'allocation':key,'gate':k,'value':row[k],'limit':lim})
 if row['old_stop24k_max_db']>-75:failures.append({'allocation':key,'gate':'retained_old_stop24k','value':row['old_stop24k_max_db'],'limit':-75})
k=.95
def clip(v):
 a=abs(v);return np.where(a<=k,v,np.sign(v)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def render(u,d,x):return np.stack([upfirdn(d.astype(float),clip(upfirdn(u.astype(float)*8,x[:,ch],up=8)),down=8) for ch in range(2)],axis=1)
def pad(a,L,start=0):return np.pad(a,((start,L-len(a)-start),(0,0)))
ref=firwin(1025,.5,window=('kaiser',12),fs=8);ref2=firwin(2049,.5,window=('kaiser',12),fs=8)
records={};cases=[]
for hz in (0,18000,20000,22000,24000):
 for amp in (.1,1.3,3.):
  n=4096;t=np.arange(n);x=np.zeros((n+1024,2));x[128:128+n,0]=amp*(np.sin(2*np.pi*hz/48000*t)+.1*np.sin(2*np.pi*701/48000*t));x[128:128+n,1]=amp*.9*np.sin(2*np.pi*(hz-137)/48000*t+.3)
  if hz==0:
   rng=np.random.default_rng(15015);x[:]=0;x[128:128+n]=amp*.1*rng.standard_normal((n,2))
  r=render(ref,ref,x);rr=render(ref2,ref2,x);base=clip(x);L=len(r);ra=pad(r,L);eb=float(rms(pad(base,L,128)-ra));LL=len(rr);conv=float(rms(pad(r,LL,128)-rr))
  case=f'{hz}_{amp}';records[case+'_input']=x;records[case+'_reference']=r;records[case+'_reference2049']=rr;records[case+'_base1']=base
  for key,(u,d) in pairs.items():
   y=render(u,d,x);er=float(rms(pad(y,L,96)-ra));row={'allocation':key,'case':case,'candidate_reference_rms':er,'base1_reference_rms':eb,'improvement_over1x_db':float(20*np.log10(max(eb,1e-30)/max(er,1e-30))),'candidate_reference_peak':float(abs(pad(y,L,96)-ra).max()),'raw_unpadded_rms':float(rms(pad(y,L)-ra)),'reference_convergence_rms':conv,'finite':bool(np.isfinite(y).all())};cases.append(row);records[case+'_'+key]=y
   if er>eb:failures.append({'allocation':key,'gate':'complete_record_no_worse_than1x','case':case,'candidate_rms':er,'base1_rms':eb,'improvement_db':row['improvement_over1x_db']})
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
np.savez(TMP/'pairs.npz',**{key+'_'+name:h for key,pair in pairs.items() for name,h in zip(('up','down'),pair)})
paths=[HERE/'PLAN.json',HERE/'run.py',TMP/'dsp-lab/src/dsp_lab/frequency_sampling.py',TMP/'dsp-lab/src/dsp_lab/provenance.py',TMP/'dsp-lab/src/dsp_lab/workspace.py',TMP/'dsp-lab/src/dsp_lab/metrics.py',TMP/'records.npz',TMP/'pairs.npz',Path(sys.executable)]
result={'worker_id':'015','question':plan['mechanism'],'kind':'prewarped_frequency_sampling_falsification','status':'falsified_complete_record_quality_gate','method':plan,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/015/run.py'],'scalar_metrics':rows,'nonlinear_cases':cases,'full_failures':failures,'hashes':{str(p):sha256(p) for p in paths},'binary_hashes':{},'binary_scope':'No compiled consumer built; Python executable hash retained','versions':{'numpy':np.__version__,'scipy':scipy.__version__},'conclusion':'See retained failures; prewarped frequency-sampling FIRs are not complete-consumer qualified and no CPU advantage is measured.','limitations':['Float32 coefficients with Float64 offline upfirdn, no Float/FMA runtime proof','Clipper-only constant knee; no upstream compressor or adaptive processing','20–28k guardband is hypothetical; old24k and adversarial22/24k cases retained','Reference convergence diagnostic only; reference not universal oracle','No CPU timing, listening, hardware, device, pin or production edits'],'artifacts':{'runnable':str(HERE/'run.py'),'private_shared':str(TMP/'dsp-lab/src/dsp_lab/frequency_sampling.py'),'records':str(TMP/'records.npz'),'coefficients':str(TMP/'pairs.npz')}}
result['hashes'].update({str(HERE/'dsp-lab.patch'):sha256(HERE/'dsp-lab.patch')})
write_json(HERE/'result.json',result)
print(json.dumps({'metrics':rows,'failures':failures,'min_improvement_db':min(c['improvement_over1x_db'] for c in cases)},indent=2))
