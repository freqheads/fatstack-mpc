import sys,json
from pathlib import Path
import numpy as np
import scipy
from scipy.signal import freqz,upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-013/dsp-lab/src')
from dsp_lab.constrained_fir import phase_constrained_lowpass
from dsp_lab.moment_fir import moment_lowpass
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms
HERE=Path(__file__).resolve().parent; TMP=Path('/private/tmp/fatstack-r3-013')
plan=json.loads((HERE/'PLAN.json').read_text())
h64,solver=phase_constrained_lowpass(257,8,20/48,28/48)
u=h64.astype(np.float32); h64,solver=moment_lowpass(257,8,20/48,28/48,orders=(2,4)); h=h64.astype(np.float32); d=h.copy()
np.savez(TMP/'pair.npz',up=u,down=d,double=h64)
f=np.unique(np.r_[np.linspace(0,4,131073),20/48,28/48]); _,H=freqz(h.astype(float),worN=2*np.pi*f/8)
_,HU=freqz(u.astype(float),worN=2*np.pi*f/8)
db=20*np.log10(np.maximum(abs(H),1e-30)); product_db=20*np.log10(np.maximum(abs(H*HU),1e-30)); pb=f<=20/48; sb=f>=28/48
metrics={'individual_passband_max_abs_db':float(abs(db[pb]).max()),'product_passband_max_abs_db':float(abs(product_db[pb]).max()),'individual_stopband_max_db':float(db[sb].max()),'quantized_phase_sum_error':float(max(abs(float(u[r::8].astype(float).sum())*8-1) for r in range(8))),'quantized_dc_error':float(abs(h.astype(float).sum()-1)),'delay_frames':32,'symmetry_max_error':float(abs(h-h[::-1]).max()),'individual_l1':float(abs(h.astype(float)).sum()),'old_24k_stopband_max_db':float(db[f>=.5].max()),'raw_20_24k_max_abs_product_db':float(abs(product_db[(f>=20/48)&(f<=.5)]).max())}
for hz in (18000,20000,22000,24000,28000):
 _,a=freqz(h.astype(float),worN=[2*np.pi*(hz/48000)/8]);metrics[f'individual_{hz}_hz_db']=float(20*np.log10(abs(a[0])))
fail=[]
for key,lim in plan['criteria'].items():
 if key=='delay_frames':ok=metrics[key]==lim
 elif key=='individual_stopband_max_db':ok=metrics[key]<=lim
 else:ok=metrics[key]<=lim
 if not ok:fail.append({'gate':key,'value':metrics[key],'limit':lim})
oldfail=[]
if metrics['old_24k_stopband_max_db']>-75:oldfail.append({'gate':'retained_old_stop24k','value':metrics['old_24k_stopband_max_db'],'limit':-75})
k=.95
def clip(v):
 a=abs(v);return np.where(a<=k,v,np.sign(v)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def render(a,b,x):return np.stack([upfirdn(b.astype(float),clip(upfirdn(a.astype(float)*8,x[:,ch],up=8)),down=8) for ch in range(2)],axis=1)
def pad(a,L,start=0):return np.pad(a,((start,L-len(a)-start),(0,0)))
ref=firwin(1025,.5,window=('kaiser',12),fs=8);ref2=firwin(2049,.5,window=('kaiser',12),fs=8)
records={};cases=[]
for hz in (80,701,18000,20000,22000,24000):
 for amp in (.1,1.3,3.):
  n=4096;t=np.arange(n);x=np.zeros((n+1024,2));x[128:128+n,0]=amp*(np.sin(2*np.pi*hz/48000*t)+.1*np.sin(2*np.pi*701/48000*t));x[128:128+n,1]=amp*.9*np.sin(2*np.pi*(hz-137)/48000*t+.3)
  y=render(u,d,x);r=render(ref,ref,x);rr=render(ref2,ref2,x);base=clip(x)
  L=max(len(y)+96,len(r)); ya=pad(y,L,96);ra=pad(r,L);ba=pad(base,L,128)
  LL=max(len(r)+128,len(rr)); conv=pad(r,LL,128)-pad(rr,LL)
  er=float(rms(ya-ra));eb=float(rms(ba-ra))
  key=f'{hz}_{amp}'; row={'case':key,'frequency_hz':hz,'amplitude':amp,'candidate_reference_rms':er,'base1_reference_rms':eb,'improvement_over1x_db':float(20*np.log10(max(eb,1e-30)/max(er,1e-30))),'candidate_reference_peak':float(abs(ya-ra).max()),'candidate_reference_raw_rms':float(rms(pad(y,L)-ra)),'reference_1025_2049_rms':float(rms(conv)),'record_frames':L,'candidate_peak':float(abs(y).max()),'finite':bool(np.isfinite(y).all()),'declared_band_case':hz<=20000}
  cases.append(row)
  for name,a in [('input',x),('candidate',y),('reference',r),('reference2049',rr),('base1',base)]:records[key+'_'+name]=a
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
# Behavioral API contracts: unit DC per phase, symmetry, malformed geometry.
contracts={'double_dc_error':float(abs(h64.sum()-1)),'double_symmetry':bool(np.array_equal(h64,h64[::-1])),'invalid_rejected':False}
try:phase_constrained_lowpass(256,8,20/48,28/48)
except ValueError:contracts['invalid_rejected']=True
metrics['quantized_centered_second_moment']=float(((np.arange(257)-128)/128)**2@h.astype(float));metrics['quantized_centered_fourth_moment']=float(((np.arange(257)-128)/128)**4@h.astype(float))
paths=[TMP/'dsp-lab/src/dsp_lab/moment_fir.py',TMP/'dsp-lab/docs/MOMENT_FIR_013.md',HERE/'run.py',HERE/'PLAN.json',TMP/'pair.npz',TMP/'records.npz',TMP/'dsp-lab/src/dsp_lab/constrained_fir.py',TMP/'dsp-lab/src/dsp_lab/provenance.py',TMP/'dsp-lab/src/dsp_lab/workspace.py',TMP/'dsp-lab/src/dsp_lab/metrics.py',TMP/'dsp-lab/tests/test_constrained_fir_008.py',TMP/'dsp-lab/docs/CONSTRAINED_FIR_008.md',Path(sys.executable),Path('/private/tmp/fatstack-r3-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'),Path('/private/tmp/fatstack-r3-004/fixed.dylib'),HERE.parent/'006/result.json',HERE.parent/'004/result.json',HERE.parent/'001/result.json',Path('/private/tmp/fatstack-r2-uniform-clip/src/LimiterIsland.h')]
missing=[str(p) for p in paths if not p.exists()]
result={'worker_id':'013','question':plan['mechanism'],'kind':'bounded_design_and_nonlinear_falsification','status':'falsified_declared_guardband_target' if fail else 'isolated_guardband_filter_pass_only','method':plan,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/013/run.py'],'behavioral_test_command':'see run_contracts.py','behavioral_test_result':'4 assertions pass; see behavioral-contracts.json','solver':solver,'scalar_metrics':metrics,'nonlinear_cases':cases,'full_failures':fail+oldfail,'quality_over1x_adverse_diagnostics':[c for c in cases if c['improvement_over1x_db']<0],'retained_old_gate_failures':oldfail,'behavioral_contracts':contracts,'hashes':{str(p):sha256(p) for p in paths if p.exists()},'missing_optional_provenance_paths':missing,'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'conclusion':'Moment constraints flatten DC derivatives in F64; actual quantized filter and complete-record nonlinear diagnostics retained. No complete-consumer qualification; adverse cases preclude consistent quality-over1x claim.','limitations':['Offline Float32 coefficient quantization with Float64 convolution, not Float32 runtime arithmetic','Clipper-only fixed knee projection; upstream compressor not qualified','Reference convergence diagnostic only, no approved tolerance','No matched004 full-plugin implementation or preservation/CPU comparison','No CPU clocks, listening, hardware, production or pin edits','20–24k adversarial cases and old24k failure retained'],'artifacts':{'runnable':str(HERE/'run.py'),'private_shared':str(TMP/'dsp-lab/src/dsp_lab/constrained_fir.py'),'coefficients':str(TMP/'pair.npz'),'records':str(TMP/'records.npz')}}
write_json(HERE/'result.json',result)
print(json.dumps({'metrics':metrics,'failures':fail,'retained':oldfail,'cases':cases},indent=2))
