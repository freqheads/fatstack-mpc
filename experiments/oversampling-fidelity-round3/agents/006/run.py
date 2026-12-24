import sys,json,os
from pathlib import Path
import numpy as np
from scipy.signal import freqz,remez,upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-006/dsp-lab/src')
from dsp_lab.joint_fir import joint_pair
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
HERE=Path(__file__).resolve().parent; TMP=Path('/private/tmp/fatstack-r3-006')
plan=json.loads((HERE/'PLAN.json').read_text())
u,d,solver=joint_pair(257,8,.45,.55,80,24)
np.savez(TMP/'pair.npz',up=u,down=d)
f=np.linspace(0,4,131073); w=2*np.pi*f/8
_,hu=freqz(u,worN=w); _,hd=freqz(d,worN=w)
passmask=f<=.45; stop=f>=.55
metrics={'product_passband_max_abs_db':float(np.max(np.abs(20*np.log10(np.maximum(np.abs(hu[passmask]*hd[passmask]),1e-30))))),'up_stopband_max_db':float(20*np.log10(np.max(np.abs(hu[stop])))),'down_stopband_max_db':float(20*np.log10(np.max(np.abs(hd[stop])))),'dc_product_abs_error':float(abs(u.sum()*d.sum()-1)),'analytical_delay_base_frames':32.0,'up_l1':float(abs(u).sum()),'down_l1':float(abs(d).sum())}
metrics['up_passband_max_abs_db']=float(np.max(np.abs(20*np.log10(np.maximum(np.abs(hu[passmask]),1e-30)))))
metrics['down_passband_max_abs_db']=float(np.max(np.abs(20*np.log10(np.maximum(np.abs(hd[passmask]),1e-30)))))
metrics['pair_coefficient_max_abs_difference']=float(np.max(np.abs(u-d)))
fail=[]
for name,ok in [('passband',metrics['product_passband_max_abs_db']<=.1),('up_stopband',metrics['up_stopband_max_db']<=-75),('down_stopband',metrics['down_stopband_max_db']<=-75),('dc',metrics['dc_product_abs_error']<=1e-5)]:
 if not ok:fail.append(name)
if not solver['success']:fail.append('solver_evaluation_budget_exhausted')
# All input and output samples retained, including zero startup/tails. Pure numeric tones.
n=4096;t=np.arange(n); x=np.zeros((n+1024,2)); x[128:n+128,0]=1.3*np.sin(2*np.pi*.393*t)+.2*np.sin(2*np.pi*.071*t);x[128:n+128,1]=1.1*np.sin(2*np.pi*.443*t+.3)
k=.95
# Actual curve formula retained from FATSTACK source: see source receipt below.
def clip(v):
 a=np.abs(v);return np.where(a<=k,v,np.sign(v)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def render(a,b):return np.stack([upfirdn(b,clip(upfirdn(a*8,x[:,ch],up=8)),down=8) for ch in range(2)],axis=1)
y=render(u,d)
ref=firwin(1025,.5,window=("kaiser",12),fs=8)
ref2=firwin(2049,.5,window=("kaiser",12),fs=8)
r=render(ref,ref)
# Compare complete longest record: analytically pad candidate by96 base frames, no fitted alignment.
y_aligned=np.pad(y,((96,0),(0,0))); L=max(len(y_aligned),len(r)); y_aligned=np.pad(y_aligned,((0,L-len(y_aligned)),(0,0))); r=np.pad(r,((0,L-len(r)),(0,0)))
b=clip(x); b=np.pad(b,((128,L-len(b)-128),(0,0)))
r2=render(ref2,ref2)
r1pad=np.pad(r,((128,0),(0,0))); LL=max(len(r1pad),len(r2)); r1pad=np.pad(r1pad,((0,LL-len(r1pad)),(0,0))); r2=np.pad(r2,((0,LL-len(r2)),(0,0)))
metrics['reference_1025_2049_complete_rms']=float(np.sqrt(np.mean((r1pad-r2)**2)))
old=np.sinc(2*.46/8*(np.arange(257)-128))*np.blackman(257);old/=old.sum()
_,oh=freqz(old,worN=np.array([2*np.pi*.45/8]));metrics['old8_product_at_passband_edge_db']=float(40*np.log10(abs(oh[0])))
metrics.update({'clipper_pair_reference_rms':float(np.sqrt(np.mean((y_aligned-r)**2))),'clipper_1x_reference_rms':float(np.sqrt(np.mean((b-r)**2))),'complete_record_samples_stereo':L,'candidate_peak':float(abs(y).max()),'complete_records_finite':bool(np.isfinite(y).all() and np.isfinite(r).all())})
records=TMP/'records.npz'
with audio_workspace() as ws:
 q=ws/'records.npz';np.savez(q,input=x,candidate=y,reference=r,candidate_analytical_pad=y_aligned,base1=b); records.write_bytes(q.read_bytes())
try:
 joint_pair(256,8,.45,.55,80,1)
 raise AssertionError('invalid geometry accepted')
except ValueError:
 metrics['invalid_geometry_contract_pass']=True
sources=[HERE/'run.py',HERE/'PLAN.json',TMP/'dsp-lab/src/dsp_lab/joint_fir.py',TMP/'dsp-lab/src/dsp_lab/provenance.py',TMP/'dsp-lab/src/dsp_lab/workspace.py',TMP/'pair.npz',records,Path(sys.executable),Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_dynamics.hpp'),Path('/private/tmp/fatstack-r2-uniform-clip/src/LimiterIsland.h')]
result={'worker_id':'006','question':plan['new_mechanism'],'kind':'bounded_design_and_falsification','status':'falsified_declared_target' if fail else 'isolated_filter_target_pass_only','method':plan,'solver':solver,'scalar_metrics':metrics,'full_failures':fail,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/006/run.py'],'hashes':{str(p):sha256(p) for p in sources},'versions':{'numpy':np.__version__},'execution_failures':[{'stage':'first_projection_attempt','error':'Missing up=8 in upfirdn caused padding error; corrected before any result emission'},{'stage':'long_reference_initial_recipe','error':'scipy remez1025 failed to converge at iteration5','retained':True,'amendment':'Reference-only fallback to declared Kaiser beta12 cutoff.5 1025/2049 taps; original candidate criteria unchanged'}],'conclusion':'Rejected under declared stopband gates and solver budget; product passband flattens old bias but nonlinear probe is worse than1x. Product-only passband leaves interpolation/decimation redistribution insufficiently constrained. Isolated result cannot qualify compressor or full plugin.','limitations':['No complete plugin integration or product build','No old8 preservation claim; intentional flat response target','Reference1025/2049 convergence diagnostic only, no approved error cutoff','No CPU clocks, hearing or hardware claims','Float64 offline only; Float32/FMA/runtime not qualified','Dense arrays retained only in temporary workspace'],'artifacts':{'pair':str(TMP/'pair.npz'),'records':str(records),'private_shared_module':str(TMP/'dsp-lab/src/dsp_lab/joint_fir.py'),'runnable':str(HERE/'run.py')}}
write_json(HERE/'result.json',result)
print(json.dumps({'solver':solver,'metrics':metrics,'failures':fail},indent=2))
