import sys,json
from pathlib import Path
import numpy as np
from scipy.signal import upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-026/dsp-lab/src')
from dsp_lab.linear_route_bound import linear_route_bound
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-026');k=.95;f=8
n=np.arange(257);t=n-128;old=np.sinc(2*.46/8*t)*(2*.46/8)*(.42-.5*np.cos(2*np.pi*n/256)+.08*np.cos(4*np.pi*n/256));old/=old.sum()
filters={'old':(old*8).astype(np.float32).astype(float),'008':np.load('/private/tmp/fatstack-r3-008/pair.npz')['up'].astype(float)*8}
ref=firwin(1025,.5,window=('kaiser',12),fs=8);ref2=firwin(2049,.5,window=('kaiser',12),fs=8)
def clip(x):return np.where(abs(x)<=k,x,np.sign(x)*(k+(1-k)*np.tanh((abs(x)-k)/(1-k))))
def render(x,u,d):return upfirdn(d,clip(upfirdn(u,x,up=8)),down=8)
def pad(x,n,start=0):return np.pad(x,(start,n-len(x)-start))
records={};rows=[]
for name,hz,amp in [('quiet_low',700,.1),('quiet_high',18000,.1),('near_knee_low',700,.6),('hot_high',18000,1.3),('history_impulse',0,0)]:
 x=np.zeros((1536,2));q=np.arange(1024)
 for ch in range(2):x[128:1152,ch]=amp*np.sin(2*np.pi*(hz+ch*13)/48000*q+.2*ch)
 if name=='history_impulse':x[127]=[2,-1.7]
 for ch in range(2):
  r=render(x[:,ch],ref*8,ref);rr=render(x[:,ch],ref2*8,ref2);base=clip(x[:,ch]);N=len(rr);ba=pad(base,N,256);ra=pad(r,N,128)
  for label,u in filters.items():
   d=u/8; y=render(x[:,ch],u,d);b=linear_route_bound(x[:,ch],u,d,8,k);delayed=pad(x[:,ch],len(y),32);err=abs(y-delayed)
   cert=b['total_bound'];assert len(cert)==len(y);assert np.max(err-cert)<1e-12
   ya=pad(y,N,224)
   row={'case':name,'channel':ch,'filter':label,'real_arithmetic_linear_certificate':b['linear_proven_real'],'actual_interpolation_peak':float(abs(upfirdn(u,x[:,ch],up=8)).max()),'interpolation_bound_peak':float(b['high_bound'].max()),'actual_bypass_peak_error':float(err.max()),'bounded_bypass_peak_error':float(cert.max()),'linear_bound_peak':float(b['linear_bound'].max()),'nonlinear_bound_peak':float(b['nonlinear_bound'].max()),'base1_reference_rms':float(rms(ba-pad(rr,N))),'oversampled_reference_rms':float(rms(ya-rr)),'reference_convergence_rms':float(rms(ra-rr)),'raw_oversampled_reference_rms':float(rms(pad(y,N)-rr)),'full_record_frames':N,'bound_violation_max':float(np.max(err-cert))}
   rows.append(row)
   for key,v in [('input',x[:,ch]),('oversampled',y),('base1',base),('reference',r),('reference2049',rr),('bound',cert)]:records[f'{name}_{ch}_{label}_{key}']=v
with audio_workspace() as ws:
 p=ws/'records.npz';np.savez(p,**records);(TMP/'records.npz').write_bytes(p.read_bytes())
paths=[HERE/'run.py',TMP/'records.npz',TMP/'dsp-lab/src/dsp_lab/linear_route_bound.py',TMP/'dsp-lab/docs/LINEAR_ROUTE_BOUND_026.md',TMP/'dsp-lab/src/dsp_lab/provenance.py',TMP/'dsp-lab/src/dsp_lab/workspace.py',TMP/'dsp-lab/src/dsp_lab/metrics.py',Path('/private/tmp/fatstack-r3-008/pair.npz'),Path('/private/tmp/fatstack-r2-uniform-clip/src/LimiterIsland.h'),Path(sys.executable)]
result={'worker_id':'026','question':'Conservative provably linear 1x opportunity including removed FIR response','kind':'offline_certificate_and_falsification','status':'real_arithmetic_bound_validated_runtime_switch_not_qualified','method':{'factor':8,'knee':k,'record':'original asymmetric stereo startup/finite tone events/silence/tails; no trimming/fitting','analytical_delay':'32 candidate,128 reference1025,256 reference2049; raw retained','bound':'abs(interpolator)*abs(history), nonlinear residual and abs(up*down-decimation - delayed delta) filter error','filters':'old Float32 taps and worker008 Float32 new 20–28k guardband taps','reference':'clipper only1025/2049 taps Kaiser12 cutoff24k; convergence retained; not compressor oracle'},'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/026/run.py'],'scalar_metrics':{'cases':len(rows),'bound_violations_above_1e12':sum(r['bound_violation_max']>1e-12 for r in rows),'linear_certified':sum(r['real_arithmetic_linear_certificate'] for r in rows)},'cases':rows,'full_failures':[r for r in rows if r['real_arithmetic_linear_certificate'] and r['actual_bypass_peak_error']>1e-6],'hashes':{str(p):sha256(p) for p in paths},'binary_hashes':{'scope':'Python numerical probe; no native plugin compiled'},'conclusion':'Real-arithmetic conservative total bound validates; linearity alone does not certify transparent1x. Filter response residual persists even low-band quiet cases; startup/tails and previous hot input matter. No1x route prototype promoted.','limitations':['No approved numeric fidelity threshold;1e-6 here only a retained non-transparency witness, not acceptance','Float64 offline convolution using Float32 coefficients; rigorous Float/FMA arithmetic margin absent','Full original clipper records only, no upstream compressor/full-plugin qualification','No runtime cost, state handover or safety upshift implementation; current-block silence cannot omit prior history','008 old24k stop failure and fullband limits remain in its original report; no tolerance relaxed','No timing, hearing, MPC execution, production or pin changes'],'artifacts':{'runnable':str(HERE/'run.py'),'records':str(TMP/'records.npz'),'private_shared':str(TMP/'dsp-lab/src/dsp_lab/linear_route_bound.py')}}
write_json(HERE/'result.json',result)
print(json.dumps(result['scalar_metrics']));print(json.dumps(rows[:4],indent=2))
