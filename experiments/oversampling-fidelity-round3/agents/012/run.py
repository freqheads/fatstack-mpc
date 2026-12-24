"""Worker012 matched zero-ISI filter design/falsification, no CPU timings."""
import sys,json,platform
from pathlib import Path
import numpy as np
from scipy.signal import upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-012/dsp-lab/src')
from dsp_lab.root_nyquist import root_raised_cosine,matched_impulse,response,polish_matched
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-012');target=json.loads((HERE/'targets.json').read_text());fs=48000;F=8
filters={};solver={};records={}
for b in target['rolloffs']:
 for w in target['kaiser_betas']:filters[f'rrc_b{b:g}_w{w}']=root_raised_cosine(F,32,b,w)
seed=root_raised_cosine(F,32,1/6)
for w in target['polish']['isi_weights']:
 h,info=polish_matched(seed,F,np.linspace(0,20000,257),np.linspace(28000,192000,1025),384000,w,max_nfev=60)
 label=f'polish_isi{w}';filters[label]=h;solver[label]=info;print(label,info,flush=True)
n=np.arange(257);t=n-128;old=np.sinc(2*.46/8*t)*(2*.46/8)*(.42-.5*np.cos(2*np.pi*n/256)+.08*np.cos(4*np.pi*n/256));old/=old.sum();filters['old']=old
rows=[];dense=np.unique(np.r_[np.linspace(0,192000,65537),20000,24000,28000]);
for name,h64 in filters.items():
 h=h64.astype(np.float32).astype(float);filters[name]=h;g=matched_impulse(h,F);delta=np.zeros(len(g));delta[32]=1;H=response(h,dense,384000);db=20*np.log10(np.maximum(abs(H),1e-30));comp=np.convolve(h*F,h)
 row={'name':name,'individual_passband_max_abs_db':float(abs(db[dense<=20000]).max()),'individual_stopband_max_db':float(db[dense>=28000].max()),'old_24k_stopband_max_db':float(db[dense>=24000].max()),'combined_base_impulse_peak_error':float(abs(g-delta).max()),'combined_base_impulse_l1_error':float(abs(g-delta).sum()),'individual_dc_error':float(abs(h.sum()-1)),'combined_20_24k_max_abs_db':float(abs(2*db[(dense>=20000)&(dense<=24000)]).max()),'combined_full_base_band_max_abs_db':float(abs(2*db[dense<=24000]).max()),'individual_l1':float(abs(h).sum()),'finite_support_energy':float(np.dot(h,h)),'matched_center_gain':float(g[32]),'delay_frames':32,'phase_sum_peak_error':float(max(abs(F*h[p::F].sum()-1) for p in range(F)))}
 row['failed_criteria']=[key for key,lim in target['criteria'].items() if (row[key]>lim)]
 row['passes_new_linear_gates']=not row['failed_criteria'];row['passes_old24k_gate']=row['old_24k_stopband_max_db']<=-75
 rows.append(row);records[name+'_h']=h;records[name+'_linear_impulse']=g
# Prospectively rank all new criteria jointly; ranking is not an acceptance substitute.
def score(row):return max(row['individual_passband_max_abs_db']/.05,10**((row['individual_stopband_max_db']+75)/20),row['combined_base_impulse_peak_error']/1e-6,row['combined_base_impulse_l1_error']/1e-5)
best=min((r for r in rows if r['name']!='old'),key=score)['name'];print('selected diagnostic candidate',best,flush=True)
k=.95
def clip(x):return np.where(abs(x)<=k,x,np.sign(x)*(k+(1-k)*np.tanh((abs(x)-k)/(1-k))))
def render(x,h):return upfirdn(h,clip(upfirdn(h*8,x,up=8)),down=8)
def pad(x,N,start=0):return np.pad(x,(start,N-len(x)-start))
refs=[firwin(N,.5,window=('kaiser',12),fs=8) for N in [1025,2049]];cases=[]
for hz in [700,18000,20000,22000,24000]:
 for amp in [.1,1.3,3]:
  x=np.zeros((1536,2));q=np.arange(1024)
  for ch in range(2):x[128:1152,ch]=amp*(.8*np.sin(2*np.pi*(hz+13*ch)/fs*q+.2*ch)+.2*np.sin(2*np.pi*(733+ch*29)/fs*q))
  records[f'input_{hz}_{amp}']=x
  for ch in range(2):
   r,rr=[render(x[:,ch],h) for h in refs];N=len(rr);base=pad(clip(x[:,ch]),N,256);ra=pad(r,N,128)
   for label in [best,'old']:
    y=render(x[:,ch],filters[label]);ya=pad(y,N,224);by=pad(x[:,ch],len(y),32)
    row={'frequency_hz':hz,'amplitude':amp,'channel':ch,'filter':label,'frames':N,'rms_error_to_reference':float(rms(ya-rr)),'base1_rms_error_to_reference':float(rms(base-rr)),'raw_rms_error_to_reference':float(rms(pad(y,N)-rr)),'reference_convergence_rms':float(rms(ra-rr)),'bypass_peak_error':float(abs(y-by).max()),'interpolated_peak':float(abs(upfirdn(filters[label]*8,x[:,ch],up=8)).max())}
    row['improvement_over_1x_db']=float(20*np.log10(max(row['base1_rms_error_to_reference'],1e-30)/max(row['rms_error_to_reference'],1e-30)));cases.append(row)
    records[f'{hz}_{amp}_{ch}_{label}_output']=y
   records[f'{hz}_{amp}_{ch}_ref1025']=r;records[f'{hz}_{amp}_{ch}_ref2049']=rr
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
np.savez(TMP/'pair.npz',up=filters[best],down=filters[best][::-1])
paths=[HERE/'run.py',HERE/'targets.json',TMP/'records.npz',TMP/'pair.npz',Path(sys.executable)]
paths+=list((TMP/'dsp-lab').rglob('*.py'))+list((TMP/'dsp-lab').rglob('*.md'))
result={'worker_id':'012','question':target['mechanism'],'kind':'bounded_design_and_falsification','status':'completed_no_promotion','method':target,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/012/run.py'],'solver':solver,'scalar_metrics':{'candidates':len(rows)-1,'linear_gate_passes':sum(r['passes_new_linear_gates'] for r in rows if r['name']!='old'),'selected_for_nonlinear_diagnostic':best,'nonlinear_channel_cases':len(cases),'candidate_cases_worse_than_1x':sum(r['improvement_over_1x_db']<0 for r in cases if r['filter']==best)},'linear_cases':rows,'nonlinear_cases':cases,'full_failures':{'linear':[r for r in rows if r['failed_criteria']],'old24k':[r['name'] for r in rows if not r['passes_old24k_gate']],'candidate_nonlinear_worse_than_1x':[r for r in cases if r['filter']==best and r['improvement_over_1x_db']<0]},'hashes':{str(p):sha256(p) for p in paths},'binary_hashes':{'scope':'Python numerical design only; no plugin binary compiled','python':sha256(sys.executable)},'environment':{'python':sys.version,'numpy':np.__version__,'platform':platform.platform()},'conclusion':'Matched finite-support filters expose a measurable PR/passband/image tradeoff. See explicit gates and all failures; linear reconstruction never establishes nonlinear quality. No candidate promoted.','limitations':['No CPU, hearing, hardware, device, production or dependency-pin claim.','Float32 taps in Float64 scipy convolution; runtime Float/FMA/denormal behavior not qualified.','Constant .95 knee clipper projection only; no compressor, dynamic knee, transition or complete-plugin validation.','48k only; old24k and fullband errors retained; 20–28k guardband is an engineering hypothesis, not approved audibility criterion.','Reference1025/2049 cutoff24k has finite support; convergence is diagnostic, not an absolute oracle.','Full original stereo events/startup/silence/tails retained; raw comparisons plus declared224-frame candidate and128-frame reference padding, no fitting or trimming.','Bounded LS solver may stop before convergence and is not proof of infeasibility.'],'artifacts':{'runnable':str(HERE/'run.py'),'private_shared':str(TMP/'dsp-lab'),'pair':str(TMP/'pair.npz'),'records':str(TMP/'records.npz')}}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_metrics']),flush=True)
