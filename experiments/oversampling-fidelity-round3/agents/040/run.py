import sys,json,hashlib,difflib
from pathlib import Path
import numpy as np,scipy
from scipy.signal import remez,freqz,upfirdn,firwin
H=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r3-040');sys.path.insert(0,str(T/'dsp-lab/src'))
from dsp_lab.hybrid_fir import hybrid_fir
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
p=json.loads((H/'PLAN.json').read_text());fail=[]
a=remez(57,[0,20/48,28/48,1],[1,0],weight=[1,10],fs=2,grid_density=32);a/=sum(a)
b=remez(33,[0,20/48,2-20/48,4],[1,0],weight=[1,10],fs=8,grid_density=32);b/=sum(b)
d=np.load('/private/tmp/fatstack-r3-008/pair.npz')['down'].astype(float)
c=upfirdn(b,a,up=4)
f=np.unique(np.r_[np.linspace(0,4,131073),20/48,28/48,.5,20000/44100]);responses={}
for name,h,rate,stop,phases in [('stageA',a,2,28/48,2),('stageB',b,8,2-20/48,4),('composite',c,8,28/48,8),('down_unchanged',d,8,28/48,8),('roundtrip',np.convolve(c,d),8,28/48,8)]:
 ff=f[f<=rate/2];_,v=freqz(h,worN=2*np.pi*ff/rate);db=20*np.log10(np.maximum(abs(v),1e-30));row={'taps':len(h),'pass_max_abs_db':float(abs(db[ff<=20/48]).max()),'stop_max_db':float(db[ff>=stop].max()),'old_stop24k_max_db':float(db[ff>=.5].max()),'pass_44k1_to20k_max_abs_db':float(abs(db[ff<=20000/44100]).max()),'dc_error':float(abs(sum(h)-1)),'phase_sum_error':float(max(abs(sum(h[i::phases])*phases-1)for i in range(phases)))};responses[name]=row
 for label,ok in [('pass',row['pass_max_abs_db']<=(.1 if name=='roundtrip' else .05)),('image',row['stop_max_db']<=-75),('dc',row['dc_error']<=1e-6)]:
  if not ok:fail.append(name+'_'+label)
 if name in ['stageA','stageB','composite'] and row['phase_sum_error']>1e-6:fail.append(name+'_phase_sums')
 for label,ok in [('retained24k',row['old_stop24k_max_db']<=-75),('retained44k1_20k',row['pass_44k1_to20k_max_abs_db']<=.1)]:
  if not ok:fail.append(name+'_'+label)
k=.95
def clip(x):
 z=abs(x);return np.where(z<=k,x,np.sign(x)*(k+(1-k)*np.tanh((z-k)/(1-k))))
def reference(x,n):
 h=firwin(n,.5,fs=8,window=('kaiser',12));return upfirdn(h,clip(upfirdn(8*h,x,up=8,axis=0)),down=8,axis=0)
def score(x,y):
 n=max(len(x),len(y));e=np.pad(x,((0,n-len(x)),(0,0)))-np.pad(y,((0,n-len(y)),(0,0)));return {'rms':float(np.sqrt(np.mean(e*e))),'peak':float(abs(e).max()),'frames':n}
records={};cases={};t=np.arange(4096)
for name,hz,sr,amp in [('linear20k',20000,48000,.01),('hot20k',20000,48000,1.3),('two_tone',20000,48000,1.3),('events',0,48000,1),('fullband22k',22000,48000,1.3),('old24k',24000,48000,1.3),('44k1_20k',20000,44100,1.3)]:
 x=np.zeros((5376,2))
 if name=='events':
  sig=.45*np.random.default_rng(9009).standard_normal((4096,2));sig[1024:2048]=0;sig[2048:2056]*=5
 else:
  sig=np.stack([amp*np.sin(2*np.pi*hz/sr*t),amp*.87*np.sin(2*np.pi*(.443 if name=='two_tone' else hz/sr)*t+.3)],axis=1)
  if name=='two_tone':sig[:,0]+=.2*np.sin(2*np.pi*.071*t)
 x[128:4224]=sig;y=hybrid_fir(x,[a,b],[2,4],d,clip);r=reference(x,1025);r2=reference(x,2049);base=np.pad(clip(x),((128,0),(0,0)));ya=np.pad(y,((96,0),(0,0)))
 cr=score(ya,r);br=score(base,r);im=float(20*np.log10(br['rms']/cr['rms']));cases[name]={'raw':score(y,r),'analytical96pad':cr,'base1_analytical128pad':br,'reference_convergence_analytical128pad':score(np.pad(r,((128,0),(0,0))),r2),'rms_improvement_over1x_db':im,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()}
 if im<0:fail.append(name+'_nonlinear_rms_vs1x')
 if cr['peak']>br['peak']:fail.append(name+'_nonlinear_peak_vs1x')
 records.update({name+'_input':x,name+'_candidate':y,name+'_reference':r,name+'_reference_long':r2})
contracts={};x=np.arange(12.).reshape(6,2);copy=x.copy();y=hybrid_fir(x,[[1],[1]],[2,4],[1],lambda z:z);contracts['explicit_gain_identity']=bool(np.array_equal(y,8*x));contracts['unmutated']=bool(np.array_equal(x,copy));contracts['deterministic']=bool(np.array_equal(y,hybrid_fir(x,[[1],[1]],[2,4],[1],lambda z:z)))
for name,args in [('bad_factor',(x,[[1]],[1],[1],lambda z:z)),('bad_filter',(x,[[1,1]],[2],[1],lambda z:z)),('bad_callback',(x,[[1]],[2],[1],lambda z:z[:,0]))]:
 try:hybrid_fir(*args);contracts[name]=False
 except ValueError:contracts[name]=True
with audio_workspace() as w:
 q=w/'records.npz';np.savez(q,**records);(T/'records.npz').write_bytes(q.read_bytes())
np.savez(T/'coefficients.npz',a=a,b=b,composite=c,down=d)
patch=''
for rel in ['src/dsp_lab/hybrid_fir.py','docs/api/hybrid_fir.md']:
 path=T/'dsp-lab'/rel;patch+=''.join(difflib.unified_diff([],path.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+rel))
(H/'dsp-lab.patch').write_text(patch)
paths=[H/'run.py',H/'PLAN.json',H/'dsp-lab.patch',T/'dsp-lab/src/dsp_lab/hybrid_fir.py',T/'dsp-lab/src/dsp_lab/provenance.py',T/'dsp-lab/src/dsp_lab/workspace.py',T/'records.npz',T/'coefficients.npz',Path('/private/tmp/fatstack-r3-008/pair.npz'),Path(sys.executable)]
r={'worker_id':'040','question':p['mechanism'],'kind':'offline_hybrid_interpolation_design_falsification','status':'falsified_declared_targets' if fail else 'offline_targets_pass','method':p,'scalar_metrics':{'responses':responses,'delay_base_frames':(57-1)/4+(33-1)/16+(257-1)/16,'composite_taps':len(c),'cases':cases,'contracts':contracts,'physical_cost_per_base_sample_per_channel':{'hybrid_interpolation_MAC':57+2*33,'current_direct_interpolation_MAC':257,'direct_decimation_MAC_unchanged':257,'hybrid_resampling_total_MAC':57+66+257,'direct_resampling_total_MAC':514,'temporary_values_per_input_frame_minimum':{'stageA':2,'stageB':8,'nonlinear':8},'fir_history_values_naive':{'stageA_base_delay_history':28,'stageB_2x_delay_history':8,'direct_down_8x_delay_history':256,'storage_note':'29/9/257 slots including current value'},'notes':'Dense polyphase counts, no symmetry/zero elision; no CPU inference. Offline SciPy additionally allocates full records/tails. Nonlinear8x work unchanged.'}},'full_failures':fail,'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/040/run.py'],'hashes':{str(q):sha256(q)for q in paths},'binary_hashes':{'status':'no_native_binary_offline_python_only'},'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'conclusion':'Rejected: hybrid2x/4x interpolation preserves32-frame delay and current direct down FIR, but composite image stop-63.93dB misses-75dB despite individual image stops below-90dB. Transition overlap near1.506cycles/base is the retained witness. Phase-sum and old/fullband gates fail. RMS improves21.26dB hot20k and5.02dB two-tone, but worsens9.21dB linear20k,4.10dB events,8.33dB22k and5.65dB44.1k20k. Dense resampling MAC380 versus514 excludes unchanged8x nonlinear work; no CPU or complete-consumer claim.','limitations':['Offline Float64 clipper only, no compressor, actual F32/FMA or complete consumer.','Fixed48k engineering guardband is not approved audible-band specification; fullband/44.1k witnesses retained.','No CPU timing, hardware, listening, production or pins changed.','Reference convergence measured, not proof of absolute fidelity; finite grid does not guarantee continuous alias bound.','Private staged shared API/contracts only; no full package qualification.'],'artifacts':{'runnable':str(H/'run.py'),'records':str(T/'records.npz'),'coefficients':str(T/'coefficients.npz'),'private_shared_tree':str(T/'dsp-lab'),'patch':str(H/'dsp-lab.patch')}}
write_json(H/'result.json',r);print(json.dumps({'responses':responses,'failures':fail,'improvement':{k:v['rms_improvement_over1x_db']for k,v in cases.items()},'contracts':contracts},indent=2))
