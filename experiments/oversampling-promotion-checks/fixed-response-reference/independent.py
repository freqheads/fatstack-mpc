"""Independent SciPy FIR and Double equation check of the Fatstack reference policy."""
from pathlib import Path
import ctypes,datetime,hashlib,json,sys
import numpy as np
from scipy.signal import upfirdn
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not(A/'independent-plan.json').exists(),'Preserve prior runs'
prior=json.loads((A/'result.json').read_text());assert prior['status']=='complete_conditional_reference_qualified'
libpath=Path('/private/tmp/fatstack-promotion-fixed-response-reference/reference.dylib');assert sha256(libpath)==prior['binary_sha256']
names=['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated'];paths={n:Path('/private/tmp/fatstack-r2-085')/(n+'-capture.npy')for n in names}
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Cross-check the conditional Gaussian/sinc limiter reference using independent SciPy upfirdn and vectorized Double knee law, then test64to128 convergence.',cases=names,factors=[64,128],support=512,cutoff=.49,sigma_base=32,continuation='1536 zero preclip frames, held final captured Float knee. Original records complete.',comparison='Unfitted complete outputs; exact source-derived512 frame latency on both implementations; no offset/gain/normalization/trim. Existing study.score engineering gates unchanged.',independence='SciPy FIR traversal and numpy tanh equation versus shared C++ FIR and softClip<double>; same declared kernel design and captured upstream graph. This validates implementation, not independent filter-design preference.',memory='One channel at a time, high-rate knee law in262144-sample blocks; no generated audio/dense arrays persisted.',locks=dict(runner=sha256(A/'independent.py'),original_plan=sha256(A/'PLAN.json'),original_result=sha256(A/'result.json'),binary=sha256(libpath),inputs={n:sha256(p)for n,p in paths.items()},score=sha256(Path(study.__file__))),limits=['Retained observer corpus; not fresh holdout, whole-chain high-rate truth, audibility or MPC qualification.','Equation differences due Double fma/tanh rounding need not be word-exact; retain words, hashes and unchanged engineering screen.'])
write_json(A/'independent-plan.json',plan);result=dict(status='running',plan_sha256=sha256(A/'independent-plan.json'),cases=[])
cap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');cap.postgain.restype=ctypes.c_float;post=np.float32(cap.postgain())
lib=ctypes.CDLL(str(libpath));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double];lib.reference.restype=None
def digest(y):return hashlib.sha256(y.tobytes()).hexdigest()
def cpp(c):
 n=len(c)+1536;k=np.ascontiguousarray(np.pad(c[:,2],(0,1536),mode='edge'),np.float32);y=np.empty((n,2))
 for ch in range(2):
  x=np.ascontiguousarray(np.pad(c[:,ch],(0,1536)));o=np.empty(n);lib.reference(x,k,o,n,64,512,.49);y[:,ch]=o
 return(y*post).astype(np.float32)
def scipy_reference(c,factor):
 n=len(c)+1536;k=np.pad(c[:,2],(0,1536),mode='edge');t=np.arange(512*factor+1,dtype=float)-256*factor;fc=.49/factor
 h=2*fc*np.sinc(2*fc*t)*np.exp(-.5*(t/(factor*32))**2);h/=h.sum();y=np.empty((n,2),np.float32)
 for ch in range(2):
  x=np.pad(c[:,ch],(0,1536));hi=upfirdn(h*factor,x,up=factor)
  # C++ consumes exactly n*factor interpolated samples. Future FIR tail cannot affect this causal record.
  hi=hi[:n*factor]
  for start in range(0,len(hi),262144):
   end=min(len(hi),start+262144);indices=np.arange(start,end,dtype=np.int64);base=indices//factor-256;phase=(indices%factor)/factor
   ka=k[np.maximum(0,base)];kb=k[np.maximum(0,base+1)];knee=ka+(kb-ka)*phase
   v=hi[start:end];magnitude=np.abs(v);span=1-knee;clipped=np.copysign(knee+span*np.tanh((magnitude-knee)/np.maximum(span,1e-300)),v)
   hard=span<=0;clipped[hard]=np.clip(v[hard],-1,1);v[:]=np.where(magnitude<knee,v,clipped)
  lo=upfirdn(h,hi,down=factor)[:n];y[:,ch]=(lo.astype(np.float32).astype(np.float64)*post).astype(np.float32)
 return y
try:
 for name,path in paths.items():
  c=np.load(path);a=cpp(c);b=scipy_reference(c,64);d=scipy_reference(c,128)
  expected=next(row['reference_sha256']for row in prior['convergence']if row['case']==name and row['axis']=='factor' and row['high']==[512,64]);assert digest(a)==expected,'Frozen C++reference not reproduced'
  row=dict(case=name,cpp64_reproduced=True,cpp64_vs_scipy64=study.score(a,b,48000),scipy128_vs64=study.score(d,b,48000),hashes=dict(cpp64=digest(a),scipy64=digest(b),scipy128=digest(d)))
  result['cases'].append(row);write_json(A/'independent-result.json',result);print(name,'independent',row['cpp64_vs_scipy64']['screen_pass'],row['cpp64_vs_scipy64']['residual_rms_dbfs'],'64to128',row['scipy128_vs64']['screen_pass'],row['scipy128_vs64']['residual_rms_dbfs'],flush=True)
 result['status']='complete_pass'if all(c['cpp64_vs_scipy64']['screen_pass']and c['scipy128_vs64']['screen_pass']for c in result['cases'])else'complete_retained_failures'
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'independent-result.json',result)
