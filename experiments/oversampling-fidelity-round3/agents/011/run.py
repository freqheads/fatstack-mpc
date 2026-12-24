import sys,json
from pathlib import Path
import numpy as np
import scipy
from scipy.signal import freqz,upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-011/dsp-lab/src')
from dsp_lab.phase_normalize import normalize_phase_dc
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms
HERE=Path(__file__).resolve().parent; TMP=Path('/private/tmp/fatstack-r3-011');plan=json.loads((HERE/'PLAN.json').read_text())
old=firwin(257,.46,window='blackman',fs=8)
guard=np.load('/private/tmp/fatstack-r3-008/pair.npz')['double']
pairs={};metrics=[];fail=[];records={};cases=[]
f=np.unique(np.r_[np.linspace(0,4,65537),20/48,28/48]);pb=f<=20/48
for name,h in [('old',old),('guard',guard)]:
 for norm in (False,True):
  key=name+('_phase' if norm else '_total');up=normalize_phase_dc(h,8) if norm else h
  u=(up*8).astype(np.float32);d=h.astype(np.float32);pairs[key]=(u,d)
  hu=freqz(u.astype(float)/8,worN=2*np.pi*f/8)[1];hd=freqz(d.astype(float),worN=2*np.pi*f/8)[1]
  du=20*np.log10(np.maximum(abs(hu),1e-30));dd=20*np.log10(np.maximum(abs(hd),1e-30))
  row={'candidate':key,'phase_dc_error':float(max(abs(u[r::8].astype(float).sum()-1) for r in range(8))),'individual_passband_max_abs_db':float(abs(du[pb]).max()),'product_passband_max_abs_db':float(abs((du+dd)[pb]).max()),'stop28k_max_db':float(du[f>=28/48].max()),'retained_stop24k_max_db':float(du[f>=.5].max()),'interpolation_phase_l1_peak':float(max(abs(u[r::8].astype(float)).sum() for r in range(8))),'interpolation_symmetry_error':float(abs(u-u[::-1]).max()),'delay_frames':32}
  metrics.append(row)
  for k,limit in plan['criteria'].items():
   if row[k]>limit:fail.append({'candidate':key,'gate':k,'value':row[k],'limit':limit})
def clip(x):
 a=abs(x);return np.where(a<=.95,x,np.sign(x)*(.95+.05*np.tanh((a-.95)/.05)))
def render(u,d,x):return np.stack([upfirdn(d.astype(float),clip(upfirdn(u.astype(float),x[:,c],up=8)),down=8) for c in range(2)],axis=1)
def pad(x,L,start=0):return np.pad(x,((start,L-start-len(x)),(0,0)))
rh=firwin(1025,.5,window=('kaiser',12),fs=8);rrh=firwin(2049,.5,window=('kaiser',12),fs=8)
fixtures=[]
for hz in (18000,20000,22000,24000):
 for amp in (.1,1.3,3.):fixtures.append((f'{hz}_{amp}',[hz,701],amp))
fixtures += [('harmonics3k',[3000],1.3),('imd7k9k',[7000,9000],1.3)]
for label,hzs,amp in fixtures:
 n=8192;t=np.arange(n);x=np.zeros((n+1024,2));v=sum((1 if i==0 else (.1 if len(hzs)>1 and hzs[1]==701 else 1))*np.sin(2*np.pi*hz/48000*t) for i,hz in enumerate(hzs));x[128:128+n,0]=amp*v;x[128:128+n,1]=amp*.9*sum(np.sin(2*np.pi*(hz-137)/48000*t+.3) for hz in hzs)/len(hzs)
 r=render(rh*8,rh,x);rr=render(rrh*8,rrh,x);base=clip(x);L=len(r);eb=float(rms(pad(base,L,128)-r));conv=float(rms(pad(r,len(rr),128)-rr))
 for suffix,a in [('input',x),('reference',r),('reference2049',rr),('base1',base)]:records[label+'_'+suffix]=a
 for key,(u,d) in pairs.items():
  y=render(u,d,x);err=pad(y,L,96)-r;er=float(rms(err));row={'candidate':key,'case':label,'rms':er,'base1_rms':eb,'improvement_over1x_db':float(20*np.log10(max(eb,1e-30)/max(er,1e-30))),'peak_error':float(abs(err).max()),'output_peak':float(abs(y).max()),'raw_rms':float(rms(pad(y,L)-r)),'reference_convergence_rms':conv,'finite':bool(np.isfinite(y).all())}
  if label in ('harmonics3k','imd7k9k'):
   # Secondary stationary projection only; primary full records above untouched.
   freqs=([3000,9000,15000,21000] if label=='harmonics3k' else [1000,5000,7000,9000,11000,19000,23000]);idx=np.arange(2048,6144)
   row['stationary_complex_error_by_hz']={str(hz):float(abs(2*np.mean(err[idx,0]*np.exp(-2j*np.pi*hz*idx/48000)))) for hz in freqs}
  cases.append(row);records[label+'_'+key]=y
  if er>eb:fail.append({'candidate':key,'gate':'complete_record_no_worse_than1x','case':label,'rms':er,'base1_rms':eb,'improvement_db':row['improvement_over1x_db']})
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
np.savez(TMP/'coefficients.npz',**{k+'_'+n:v for k,p in pairs.items() for n,v in zip(('up','down'),p)})
contracts={'owned_output':not np.shares_memory(normalize_phase_dc(old,8),old),'phase_error_double':float(max(abs(normalize_phase_dc(old,8)[r::8].sum()*8-1) for r in range(8))),'invalid_rejections':0}
for a,factor in [(np.zeros(17),8),(old,0),(np.array([float('nan')]*17),8)]:
 try:normalize_phase_dc(a,factor)
 except ValueError:contracts['invalid_rejections']+=1
paths=[HERE/'PLAN.json',HERE/'run.py',TMP/'dsp-lab/src/dsp_lab/phase_normalize.py',TMP/'dsp-lab/src/dsp_lab/provenance.py',TMP/'dsp-lab/src/dsp_lab/workspace.py',TMP/'dsp-lab/src/dsp_lab/metrics.py',TMP/'records.npz',TMP/'coefficients.npz',Path('/private/tmp/fatstack-r3-008/pair.npz'),Path('/private/tmp/fatstack-r2-uniform-clip/src/LimiterIsland.h'),Path(sys.executable)]
r={'worker_id':'011','question':plan['mechanism'],'kind':'phase_normalization_falsification','status':'falsified_as_sufficient_quality_fix','method':plan,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/011/run.py'],'source_binary_input_shared_hashes':{str(p):sha256(p) for p in paths},'binary_scope':'Python executable only; no compiled consumer','scalar_metrics':metrics,'complete_record_cases':cases,'behavioral_contracts':contracts,'full_failures':fail,'conclusion':'Per-phase normalization is not sufficient evidence of quality over1x. Every adverse complete-record and spectral gate remains reported. See measured deltas between total and phase variants.','limitations':['Offline Float32 taps and Float64 convolution, not compiled Float/FMA runtime','Old filter generated mathematically with scipy, not byte-exact C++ coefficient capture','Constant-knee clipper only; upstream compressor, adaptive handovers and complete consumer not qualified','Guardband is an unapproved hypothesis; retained24k failure and22/24k records remain','Reference convergence diagnostic only; no hearing or convergence tolerance approved','No CPU clocks, devices, hardware, listening, production, pins or shared checkout edits'],'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'artifacts':{'runnable':str(HERE/'run.py'),'records':str(TMP/'records.npz'),'coefficients':str(TMP/'coefficients.npz'),'private_shared':str(TMP/'dsp-lab/src/dsp_lab/phase_normalize.py')}}
write_json(HERE/'result.json',r)
print(json.dumps({'metrics':metrics,'contracts':contracts,'failure_count':len(fail),'worst_improvement_db':min(c['improvement_over1x_db'] for c in cases)},indent=2))
