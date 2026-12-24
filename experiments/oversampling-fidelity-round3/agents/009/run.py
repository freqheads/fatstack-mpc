import sys,json
from pathlib import Path
import numpy as np
import scipy
from scipy.signal import remez,freqz,firwin,upfirdn
sys.path.insert(0,'/private/tmp/fatstack-r3-009/dsp-lab/src')
from dsp_lab.cascade_fir import cascade_fir
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
H=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r3-009');p=json.loads((H/'PLAN.json').read_text()); fs=p['stage_rates']; lens=p['stage_lengths']; edges=p['stage_stopband_edges_base']
filters=[]; stages=[]; fail=[]
f=np.linspace(0,.45,16385); combined=np.ones(len(f),complex)
for i,(n,rate,edge) in enumerate(zip(lens,fs,edges)):
 h=remez(n,[0,.45,edge,rate/2],[1,0],weight=p['remez_weights'],fs=rate,maxiter=100,grid_density=32);h/=h.sum();filters.append(h)
 _,v=freqz(h,worN=2*np.pi*f/rate); _,stop=freqz(h,worN=2*np.pi*np.linspace(edge,rate/2,32769)/rate)
 d={'stage':i+1,'taps':n,'rate':rate,'passband_max_abs_db':float(np.max(np.abs(20*np.log10(abs(v))))),'stopband_max_db':float(20*np.log10(max(abs(stop)))),'dc_error':float(abs(h.sum()-1)),'l1':float(abs(h).sum())};stages.append(d);combined*=v
 for name,ok in [('passband',d['passband_max_abs_db']<=.05),('stopband',d['stopband_max_db']<=-75),('dc',d['dc_error']<=1e-12)]:
  if not ok:fail.append(f'stage{i+1}_{name}')
round_db=float(np.max(np.abs(40*np.log10(abs(combined))))); delay=sum((n-1)/r for n,r in zip(lens,fs))
if round_db>.1:fail.append('roundtrip_passband')
if delay!=32:fail.append('latency')
k=.95
def clip(x):
 a=abs(x);return np.where(a<=k,x,np.sign(x)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def ref(x,n):
 h=firwin(n,.5,window=('kaiser',12),fs=8)
 return upfirdn(h,clip(upfirdn(h*8,x,up=8,axis=0)),down=8,axis=0)
def compare(a,b):
 L=max(len(a),len(b));a=np.pad(a,((0,L-len(a)),(0,0)));b=np.pad(b,((0,L-len(b)),(0,0)));return {'rms':float(np.sqrt(np.mean((a-b)**2))),'peak':float(abs(a-b).max()),'frames':L}
t=np.arange(4096);cases={};records={}
for name in ['linear20k','hot20k','two_tone','events']:
 x=np.zeros((5376,2));freq=20000/48000
 if name=='events':
  rng=np.random.default_rng(9009);sig=.45*rng.standard_normal((4096,2));sig[1024:2048]=0;sig[2048:2056]*=5
 else:
  amp=.01 if name=='linear20k' else 1.3
  sig=np.stack([amp*np.sin(2*np.pi*freq*t),amp*.87*np.sin(2*np.pi*(.443 if name=='two_tone' else freq)*t+.3)],axis=1)
  if name=='two_tone':sig[:,0]+=.2*np.sin(2*np.pi*.071*t)
 x[128:4224]=sig;y=cascade_fir(x,filters,filters,clip);r=ref(x,1025);r2=ref(x,2049)
 ya=np.pad(y,((96,0),(0,0)));b=np.pad(clip(x),((128,0),(0,0)))
 m={'candidate_reference_raw':compare(y,r),'candidate_reference_analytical96pad':compare(ya,r),'base1_reference_analytical128pad':compare(b,r),'reference_convergence_analytical128pad':compare(np.pad(r,((128,0),(0,0))),r2),'candidate_peak':float(abs(y).max()),'input_sha256':None};m['rms_improvement_over1x_db']=float(20*np.log10(m['base1_reference_analytical128pad']['rms']/m['candidate_reference_analytical96pad']['rms']));cases[name]=m;records.update({name+'_input':x,name+'_candidate':y,name+'_reference':r,name+'_reference_long':r2})
contracts={}
x=np.arange(12,dtype=float).reshape(6,2);contracts['single_tap_explicit_up_gain_exact']=bool(np.array_equal(cascade_fir(x,[[1]],[[1]],lambda a:a),2*x))
original=x.copy();a=cascade_fir(x,filters,filters,lambda v:v);b=cascade_fir(x,filters,filters,lambda v:v);contracts['input_unchanged']=bool(np.array_equal(x,original));contracts['fresh_state_deterministic']=bool(np.array_equal(a,b))
for label,args in [('even_filter',(x,[[1,1]],[[1]],lambda a:a)),('shape_callback',(x,[[1]],[[1]],lambda a:a[:,0]))]:
 try:cascade_fir(*args);contracts[label]=False
 except ValueError:contracts[label]=True
if not all(contracts.values()):fail.append('generic_contract')
with audio_workspace() as w:
 q=w/'records.npz';np.savez(q,**records);(T/'records.npz').write_bytes(q.read_bytes())
np.savez(T/'coefficients.npz',**{f'stage{i+1}':h for i,h in enumerate(filters)})
for name in cases:cases[name]['input_sha256']=__import__('hashlib').sha256(records[name+'_input'].tobytes()).hexdigest()
paths=[H/'run.py',H/'PLAN.json',T/'dsp-lab/src/dsp_lab/cascade_fir.py',T/'dsp-lab/src/dsp_lab/provenance.py',T/'dsp-lab/src/dsp_lab/workspace.py',T/'records.npz',T/'coefficients.npz',Path(sys.executable)]
r={'worker_id':'009','question':p['new_mechanism'],'kind':'bounded_filter_design_and_nonlinear_falsification','status':'falsified_declared_filter_target' if fail else 'isolated_filter_target_pass','method':p,'scalar_metrics':{'stages':stages,'combined_interpolation_passband_max_abs_db':round_db/2,'combined_roundtrip_passband_max_abs_db':round_db,'analytical_roundtrip_delay_frames':delay,'cases':cases,'contracts':contracts},'full_failures':fail,'execution_failures':[{'stage':'first_contract_assertion','error':'Incorrect identity expectation for a unit-tap interpolator scaled by2; the explicit API predicts2*x, notx. Corrected expected value and retained failure; no candidate design or thresholds changed.'}],'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/009/run.py'],'hashes':{str(q):sha256(q) for q in paths},'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'conclusion':'Redesigned 32-frame multistage filter retains independent drive constraints; see all declared failures. No target adjustment or promotion. Complete offline clipper records are measurements only.','limitations':['Float64 offline clipper only; no compressor or complete plugin, Float32/FMA or callback/state qualification.','Reference convergence is measured, no approved nonlinear or hearing threshold.','No CPU timing, hardware, music, listening, production or dependency pin changes.','No universal alias bound from per-stage filter stops; nonlinear comparison includes all generated artifacts.','Generic private proposal only; package/full shared suite not run.'],'artifacts':{'runnable':str(H/'run.py'),'coefficients':str(T/'coefficients.npz'),'records':str(T/'records.npz'),'private_shared_module':str(T/'dsp-lab/src/dsp_lab/cascade_fir.py')}}
write_json(H/'result.json',r);print(json.dumps({'stages':stages,'roundtrip_db':round_db,'delay':delay,'failures':fail,'case_improvements':{k:v['rms_improvement_over1x_db'] for k,v in cases.items()},'contracts':contracts},indent=2))
