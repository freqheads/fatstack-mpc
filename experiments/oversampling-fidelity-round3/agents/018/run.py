import sys,json,difflib
from pathlib import Path
import numpy as np
import scipy
from scipy.signal import freqz,upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-018/dsp-lab/src')
from dsp_lab.minimax_fir import constrained_minimax
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms,harmonic_components
from dsp_lab.signals import time_axis,tone
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-018')
plan=json.loads((HERE/'PLAN.json').read_text()); F=8;N=257
f=np.unique(np.r_[np.linspace(0,4,131073),20/48,28/48,.49,.5,.51]);omega=2*np.pi*f/F
variants=[];coeff={};failures=[]
def amplitude(h,f):
 return np.real(freqz(h,worN=2*np.pi*np.asarray(f)/8)[1]*np.exp(1j*2*np.pi*np.asarray(f)/8*128))
def db(x):return 20*np.log10(np.maximum(abs(x),1e-30))
for spec in plan['variants']:
 name=spec['name'];kwargs={k:spec[k] for k in ('pass_edge','stop_edge','stop_weight')}
 u64,us=constrained_minimax(N,F,**kwargs,phase_flat=True)
 fp=np.linspace(0,spec['pass_edge'],1025);target=1/amplitude(u64,fp)
 d64,ds=constrained_minimax(N,F,**kwargs,pass_target=target)
 u=u64.astype(np.float32);d=d64.astype(np.float32);coeff[name+'_up']=u;coeff[name+'_down']=d
 U=amplitude(u.astype(float),f);D=amplitude(d.astype(float),f);P=U*D
 pb=f<=spec['pass_edge'];sb=f>=spec['stop_edge']
 metrics={'product_passband_max_abs_db':float(abs(db(P[pb])).max()),'individual_stopband_max_db':float(max(db(U[sb]).max(),db(D[sb]).max())),'quantized_dc_error':float(max(abs(u.astype(float).sum()-1),abs(d.astype(float).sum()-1))),'quantized_phase_sum_error':float(max(abs(float(u[r::8].astype(float).sum())*8-1) for r in range(8))),'delay_frames':32,'phase_error_passband_rad':float(max(abs(np.angle(freqz(u.astype(float),worN=omega[pb])[1]*freqz(d.astype(float),worN=omega[pb])[1]*np.exp(1j*omega[pb]*256))))),'old_fullband_product_max_abs_db':float(abs(db(P[f<=.49])).max()),'old_24k_stop_max_db':float(max(db(U[f>=.5]).max(),db(D[f>=.5]).max())),'linear_phase_group_delay_frames':32}
 for hz in (18000,20000,22000,24000):
  for sr in (44100,48000):metrics[f'product_{hz}Hz_at{sr}_dB']=float(db(amplitude(u.astype(float),[hz/sr])*amplitude(d.astype(float),[hz/sr]))[0])
 for label,h in [('up',u),('down',d)]:
  for order in (2,4):metrics[f'{label}_scaled_moment{order}']=float((((np.arange(N)-128)/128)**order)@h.astype(float))
 for key,lim in plan['criteria'].items():
  ok=metrics[key]==lim if key=='delay_frames' else metrics[key]<=lim
  if not ok:failures.append({'variant':name,'gate':key,'value':metrics[key],'limit':lim})
 for key,lim in [('old_fullband_product_max_abs_db',.1),('old_24k_stop_max_db',-75)]:
  if metrics[key]>lim:failures.append({'variant':name,'gate':key,'value':metrics[key],'limit':lim,'retained_old_gate':True})
 variants.append({'name':name,'up_solver':us,'down_solver':ds,'scalar_metrics':metrics})
 write_json(TMP/'design-progress.json',variants);print(name,metrics,flush=True)
np.savez(TMP/'pair.npz',**coeff)
k=.95
def clip(x):
 a=abs(x);return np.where(a<=k,x,np.sign(x)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def render(a,b,x):return np.stack([upfirdn(b.astype(float),clip(upfirdn(a.astype(float)*8,x[:,ch],up=8)),down=8) for ch in range(2)],axis=1)
def pad(a,L,start=0):return np.pad(a,((start,L-len(a)-start),(0,0)))
ref=firwin(1025,.5,window=('kaiser',12),fs=8);ref2=firwin(2049,.5,window=('kaiser',12),fs=8)
cases=[];records={};u=coeff['guardband_up'];d=coeff['guardband_down']
for sr,hzs in [(48000,(80,701,18000,20000,22000,24000)),(44100,(18000,20000))]:
 for hz in hzs:
  for amp in (.1,1.3,3.):
   for phase in (0.,.7,1.7):
    t=time_axis(sr,4096);x=np.zeros((5248,2));x[128:4224,0]=amp*(tone(t,hz)+.1*tone(t,701));x[128:4224,1]=amp*.9*np.sin(2*np.pi*(hz-137)*t+phase+.3)
    # Add finite sharp transient and silence/wake events without replacing original signals.
    x[1500:1537]=0;x[2600,0]+=amp
    x=x.astype(np.float32).astype(float)
    y=render(u,d,x);r=render(ref,ref,x);rr=render(ref2,ref2,x);base=clip(x)
    L=max(len(y)+96,len(r));ya=pad(y,L,96);ra=pad(r,L);ba=pad(base,L,128)
    LL=max(len(r)+128,len(rr));er=float(rms(ya-ra));eb=float(rms(ba-ra)); key=f'{sr}_{hz}_{amp}_{phase}'
    row={'case':key,'sample_rate':sr,'hz':hz,'amplitude':amp,'phase':phase,'candidate_reference_rms':er,'base1_reference_rms':eb,'improvement_over1x_db':float(20*np.log10(max(eb,1e-30)/max(er,1e-30))),'candidate_reference_peak':float(abs(ya-ra).max()),'candidate_reference_raw_rms':float(rms(pad(y,L)-ra)),'reference1025_2049_rms':float(rms(pad(r,LL,128)-pad(rr,LL))),'finite':bool(np.isfinite(y).all()),'frames_complete':L,'inside_normalized_guardband':hz/sr<=20/48}
    cases.append(row)
    for label,a in [('input',x),('candidate',y),('ref1025',r),('ref2049',rr),('base1',base)]:records[key+'_'+label]=a
# Separate stationary harmonic phase/amplitude diagnostics, analytically aligned, no fit.
t=time_axis(48000,8192);sx=np.stack([1.3*tone(t,701),1.3*np.sin(2*np.pi*701*t+.7)],axis=1)
sy=render(u,d,sx);ss=render(ref,ref,sx);base=clip(sx);harm=[]
for h in (1,3,5,7,9):
 start=512;end=7680;idx=np.arange(start,end);basis=np.exp(-2j*np.pi*701*h/48000*idx)
 yc=2*np.mean(sy[start+32:end+32,0]*basis);rc=2*np.mean(ss[start+128:end+128,0]*basis);bc=2*np.mean(base[start:end,0]*basis)
 harm.append({'harmonic':h,'candidate_magnitude':float(abs(yc)),'reference_magnitude':float(abs(rc)),'base1_magnitude':float(abs(bc)),'candidate_reference_complex_abs_error':float(abs(yc-rc)),'base1_reference_complex_abs_error':float(abs(bc-rc)),'candidate_reference_phase_rad':float(np.angle(yc/rc))})
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez_compressed(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
contracts={'invalid_specs_rejected':0,'owned_symmetric':True,'unity_dc_derivatives_f64':True}
for args in [(256,8,.4,.6),(257,1,.4,.6),(257,8,.6,.4)]:
 try:constrained_minimax(*args)
 except ValueError:contracts['invalid_specs_rejected']+=1
for order in (0,2,4):
 q=1 if order==0 else 0
 contracts['unity_dc_derivatives_f64'] &= bool(abs(((((np.arange(N)-128)/128)**order)@u64)-q)<1e-9 and abs(((((np.arange(N)-128)/128)**order)@d64)-q)<1e-9)
contracts['owned_symmetric']=bool(u64.flags.owndata and np.array_equal(u64,u64[::-1]) and d64.flags.owndata and np.array_equal(d64,d64[::-1]))
write_json(HERE/'behavioral-contracts.json',contracts)
paths=[HERE/'run.py',HERE/'PLAN.json',TMP/'pair.npz',TMP/'records.npz',TMP/'dsp-lab/src/dsp_lab/minimax_fir.py',Path(sys.executable)]
paths.extend(TMP/'dsp-lab/src/dsp_lab'/p for p in ('provenance.py','workspace.py','metrics.py','signals.py'))
result={'worker_id':'018','question':plan['question'],'kind':'constrained_minimax_design_and_falsification','status':'guardband_filter_gates_pass_old_fullband_and_quality_over1x_not_established','method':plan,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/018/run.py'],'variants':variants,'full_failures':failures,'nonlinear_cases':cases,'quality_over1x_adverse_diagnostics':[c for c in cases if c['improvement_over1x_db']<0],'harmonic_diagnostics':harm,'behavioral_contracts':contracts,'hashes':{str(p):sha256(p) for p in paths},'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'conclusion':'Explicit constrained equal-ripple pair tested as an intentional filter-response redesign. Retained old full-band/24k failures and any adverse complete-record nonlinear diagnostics prevent a universal fidelity claim.','limitations':['Float32 coefficient quantization with Float64 convolution; no production Float32/FMA arithmetic qualification','Clipper projection only, no compressor/full consumer qualification','Guardband normalized20/48 means18.375k at44.1k;20k is not all-rate passband','References are Kaiser12 projections; convergence is self consistency and no nonlinear acceptance threshold was approved','No CPU clocks, hearing, hardware, device, pin or production changes','Nonlinear tests apply primary guardband variant only; other two are filter design falsification controls'], 'artifacts':{'runnable':str(HERE/'run.py'),'shared_api':str(TMP/'dsp-lab/src/dsp_lab/minimax_fir.py'),'coefficients':str(TMP/'pair.npz'),'records':str(TMP/'records.npz')},'binary_hashes':{'python':sha256(Path(sys.executable)),'plugin_binary':None},'input_hashes':'Contained in retained records.npz archive hash; individual case inputs are float32-quantized explicit analytic probes.'}
write_json(HERE/'result.json',result)
print(json.dumps({'failures':failures,'cases':len(cases),'adverse':len(result['quality_over1x_adverse_diagnostics']),'contracts':contracts},indent=2))
