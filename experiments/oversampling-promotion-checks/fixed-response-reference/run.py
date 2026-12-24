"""Prospective Fatstack fixed-response conditional reference qualification."""
from pathlib import Path
from types import SimpleNamespace
import ctypes,datetime,hashlib,importlib.util,json,subprocess,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-promotion-fixed-response-reference')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not (A/'PLAN.json').exists() and not T.exists(),'Fresh stage required'
T.mkdir();names=['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated'];paths={n:Path('/private/tmp/fatstack-r2-085')/(n+'-capture.npy')for n in names}
source=A/'reference.cpp';include=Path('/private/tmp/fatstack-r4-045/dsp-lab/src/dsp_lab/include')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(include),'-dynamiclib',str(source),'-o',str(T/'reference.dylib')]
host=Path('/private/tmp/fatstack-stable-island-final/host');capture=Path('/private/tmp/fatstack-r2-085/capture.dylib');candidates={label:Path('/private/tmp/fatstack-r4-noise-package')/('wheel-support-'+label+'-off.dylib')for label in ['adaptive','fixed']};release=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
recipe=R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py'
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Qualify a fixed-response conditional limiter-island reference on retained captured streams, then assess actual current wrappers against it. Not a full-chain oracle.',hypothesis='Stretching Blackman window changed transition width in earlier support checks; truncating a fixed Gaussian kernel should permit support convergence without redefining the response at every support.',reference=dict(cutoff=.49,gaussian_sigma_base_frames=32,arithmetic='Double interpolation/clip/FIR, captured Float knee; final outputFloat and existing Float postgain. Shared DSP Lab softClip<double> and FIR.',kernel='normalized sinc lowpass * exp(-0.5*(t_high/(factor*32))^2); factor normalization explicit; unchanged knee phase n-support/2+phase/factor.'),convergence=dict(support_pairs=[[512,1024]],factor=32,factor_pairs=[[16,32],[32,64]],support=512),continuation='1536 zero preclip samples, final captured knee held, for conditional convergence only.',gate='Unchanged study.score engineering screen, not hearing threshold. Preserve failed cases; no default promotion inferred.',wrapper_panel=dict(cases=names[:4],inputs='Original workload recipe followed by1536 exact-zero INPUT samples. Actual core recapture must reproduce old prefix words. Core outputs/gains/knees are observed, not assumed.',controls='Recipe Fatness/Color/Gain; AutoGainoff Mix100 Outputnominal0 default as historical host. Full candidate1x vs release and captured observer-core delayed32 must be word exact.',callbacks=128,rate=48000,ceilings=[1,2,4,8],policies=['adaptive','fixed'],reference='New actual extended upstream capture; support512 factor64, leading480zeros to product32 vs reference512, render additional reference zero continuation for complete common length. Actual input/core tail included, no trim/normalization/gain fitting. Reference remains conditional on actual upstream Float graph.'),locks=dict(runner=sha256(A/'run.py'),source=sha256(source),headers={str(p):sha256(p)for p in include.rglob('*.hpp')},inputs={n:sha256(p)for n,p in paths.items()},host=sha256(host),capture=sha256(capture),release=sha256(release),candidates={n:sha256(p)for n,p in candidates.items()},recipe=sha256(recipe),score=sha256(Path(study.__file__))),command=cmd,limits=['Exploratory replacement reference; earlier failures retained.','Independent processing rate/support checks do not prove ideal full-chain response or subjective improvement.','No CPU, MPC, ARM or listening claim.','Higher sampling at limiter does not remove already-captured upstream aliases.'])
write_json(A/'PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'PLAN.json'),convergence=[],wrapper=[],controls=[])
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
try:
 q=subprocess.run(cmd,capture_output=True,text=True);result['build']=dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr);assert q.returncode==0,q.stderr
 lib=ctypes.CDLL(str(T/'reference.dylib'));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double];lib.reference.restype=None
 cap=ctypes.CDLL(str(capture));cap.postgain.restype=ctypes.c_float;post=np.float32(cap.postgain());cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int];cap.capture.restype=None
 def render(c,s,f,extra):
  n=len(c)+extra;k=np.ascontiguousarray(np.pad(c[:,2],(0,extra),mode='edge'),np.float32);y=np.empty((n,2))
  for ch in range(2):
   x=np.ascontiguousarray(np.pad(c[:,ch],(0,extra)),np.float64);o=np.empty(n);lib.reference(x,k,o,n,f,s,.49);y[:,ch]=o
  return(y*post).astype(np.float32)
 for name,path in paths.items():
  c=np.load(path);ys={(512,f):render(c,512,f,1536)for f in [16,32,64]};ys[(1024,32)]=render(c,1024,32,1536)
  for typ,lo,hi in [('support',(512,32),(1024,32)),('factor',(512,16),(512,32)),('factor',(512,32),(512,64))]:
   delta=hi[0]-lo[0];a=ys[hi];b=np.pad(ys[lo][:-delta],((delta,0),(0,0)))if delta else ys[lo]
   result['convergence'].append(dict(case=name,axis=typ,low=lo,high=hi,metrics=study.score(a,b,48000),reference_sha256=digest(a),candidate_sha256=digest(b)))
  target=ys[(512,64)]
  for label,y,expected in [('identity',target,True),('half',target*.5,False),('mute',np.zeros_like(target),False),('delay1',np.pad(target[:-1],((1,0),(0,0))),False)]:
   m=study.score(target,y,48000);result['controls'].append(dict(case=name,control=label,expected_pass=expected,metrics=m))
  write_json(A/'result.json',result);print(name,[(r['axis'],r['low'],r['high'],r['metrics']['screen_pass'],round(r['metrics']['residual_rms_dbfs'],2))for r in result['convergence']if r['case']==name],flush=True)
 result['convergence_pass']=all(r['metrics']['screen_pass']for r in result['convergence']if r['axis']=='support' or r['low']==(512,32))
 result['controls_pass']=all(r['metrics']['screen_pass']==r['expected_pass']for r in result['controls'])
 # This is an exploratory measured panel even if convergence fails; never promote on failure.
 spec=importlib.util.spec_from_file_location('fatstack_original_recipe',recipe);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for name in names[:4]:
  x,controls=module.workload(name,48000);old=np.load(paths[name]);x=np.pad(x,((0,1536),(0,0)));c=np.empty((len(x),8),np.float64);cap.capture(x,len(x),*controls,c,0)
  assert np.array_equal(c[:len(old)].view(np.uint64),old.view(np.uint64)), 'Actual recapture prefix mismatch'
  assert np.all(c[:,3]==1),'Dynamic core output gain unsupported in this declared panel'
  ref=render(c,512,64,480);outcomes={}
  for label,path in [('released1x',release),*candidates.items()]:
   for factor in ([1]if label=='released1x'else[1,2,4,8]):
    y,trace=study.render(SimpleNamespace(output=host.parent,plugin=path),x,48000,128,controls,str(factor)+'x')
    outcomes[(label,factor)]=y;aligned=np.pad(y,((480,0),(0,0)));assert len(aligned)==len(ref)
    result['wrapper'].append(dict(case=name,label=label,ceiling=factor,controls=controls,input_sha256=digest(x),capture_sha256=digest(c),output_sha256=digest(y),reference_sha256=digest(ref),metrics=study.score(ref,aligned,48000),raw_prefix_metrics=study.score(ref[:len(y)],y,48000),trace=trace))
  delayed=np.pad(c[:,4:6].astype(np.float32),((32,0),(0,0)))[:len(x)]
  for label in ['released1x','adaptive','fixed']:
   assert np.array_equal(outcomes[(label,1)].view(np.uint32),delayed.view(np.uint32)), label+'1x does not match actual observer core'
  one=next(r['metrics']['residual_rms_dbfs']for r in result['wrapper']if r['case']==name and r['label']=='released1x')
  for r in result['wrapper']:
   if r['case']==name:r['rms_improvement_over_released1x_db']=one-r['metrics']['residual_rms_dbfs']
  write_json(A/'result.json',result);print('wrapper',name,[(r['label'],r['ceiling'],round(r['rms_improvement_over_released1x_db'],3))for r in result['wrapper']if r['case']==name],flush=True)
 result['binary_sha256']=sha256(T/'reference.dylib');result['status']='complete_conditional_reference_qualified'if result['convergence_pass']and result['controls_pass']else'complete_reference_unqualified'
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'result.json',result)
