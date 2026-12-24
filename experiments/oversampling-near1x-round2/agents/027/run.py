from pathlib import Path
import ctypes,json,sys,subprocess,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-027');P.mkdir(exist_ok=True)
I=P/'dsp-lab/src/dsp_lab/include/dsp_lab';I.mkdir(parents=True,exist_ok=True)
for h in get_include().joinpath('dsp_lab').glob('*.hpp'):shutil.copy2(h,I/h.name)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'allocation.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'allocation.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
dll.allocation.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
dll.single.argtypes=dll.allocation.argtypes;dll.base.argtypes=[f64,f32,f64,ctypes.c_int]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);k=np.full(n,.7,np.float32)
def render(x,f,up=16,down=48):
 y=np.empty(n,np.float64);dll.allocation(x,k,y,n,f,up,down,.46);return y.astype(np.float32)
def reference(x,f):
 y=np.empty(n,np.float64);ref.reference(x,k,y,n,f,128,.49);return y.astype(np.float32)
def score(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
def align(y,d):return np.pad(y,(d,0))
rows=[];raw={}
recipes=[('impulse',np.r_[np.zeros(1024),1.5,np.zeros(n-1025)]),('20k_linear',signals.tone(t,48000*1707/4096,.001)),('20k_clipped',signals.tone(t,48000*1707/4096,1.5)),('two_tone',signals.tone(t,7913,.9)+signals.tone(t,13937,.7)),('alternating',np.where(np.arange(n)%2,1.5,-1.5)),('transients',signals.normal_noise(.8,n,seed=27027)*np.exp(-np.remainder(t,.021)/.003))]
for name,z in recipes:
 x=np.ascontiguousarray(z,np.float64);x[:512]=0;x[-1024:]=0;hi=reference(x,128);hi64=reference(x,64)
 # Raw1x shared law is exported from the same native adapter.
 y1=np.empty(n,np.float64);dll.base(x,k,y1,n);base=y1.astype(np.float32)
 raw[name+'_input']=x;raw[name+'_reference128']=hi
 for f in (2,4,8):
  y=render(x,f);old=render(x,f,32,32)
  rows.append({'name':name,'factor':f,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'old_samefactor_preservation':score(old,y),'candidate_vs_long_reference_analytical96pad':score(np.pad(hi,(0,96)),align(y,96)),'base1_vs_long_reference_analytical128pad':score(np.pad(hi,(0,128)),align(base,128)),'long64_128_convergence':score(hi,hi64),'impulse_peak_frame':int(np.argmax(abs(y))) if name=='impulse' else None,'candidate_peak':float(np.max(abs(y)))})
  raw[name+'_candidate'+str(f)]=y
# chunk/reset contracts are exercised by two native entry points using identical shared plans.
levels=[]
for hz in (1000,10000,20000,21000,22500):
 x=np.ascontiguousarray(signals.tone(t,hz,.001),np.float64)
 for f in (2,4,8):
  y=render(x,f);old=render(x,f,32,32);phase=2*np.pi*hz*(np.arange(n)-32)/48000;sl=slice(2048,6144)
  def level(a):return float(20*np.log10(np.hypot(2*np.mean(a[sl]*np.sin(phase[sl])),2*np.mean(a[sl]*np.cos(phase[sl])))/.001))
  levels.append({'hz':hz,'factor':f,'candidate_gain_db':level(y),'old_gain_db':level(old)})
np.savez(P/'complete-records.npz',**raw)
contract=[]
for f in (2,4,8):
 x=np.ascontiguousarray(recipes[3][1],np.float64);y=render(x,f);z=np.empty(n,np.float64);dll.single(x,k,z,n,f,16,48,.46)
 contract.append({'factor':f,'single_frame_vs_block32_exact':bool(np.array_equal(y.view(np.uint32),z.astype(np.float32).view(np.uint32))),'reset_reproducible':bool(np.array_equal(y.view(np.uint32),render(x,f).view(np.uint32)))})
r={'worker_id':'027','question':'Shorter interpolator/longer decimator at32frame total group delay','kind':'experiment','status':'isolated_native_topology_tested_not_promoted','method':'Fatstack coefficient/topology adapter uses unchanged private snapshot of pinned DSP Lab double FIR mechanisms and actual Float/FMA softClip; supports16+48 versus32+32, cutoff.46; no new generic API. Whole original mono diagnostic records duplicated for scorer. Declared analytical96frame padding versus128frame reference, raw old samefactor preservation retained. Native AppleARM64 isolated clipper, not full wrapper.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'adapter':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'candidate':sha256(P/'allocation.dylib'),'shared_fir':sha256(I/'runtime_fir.hpp'),'shared_dynamics':sha256(I/'runtime_dynamics.hpp'),'raw_complete_records':sha256(P/'complete-records.npz')},'scalar_results':{'preservation_passes':sum(z['old_samefactor_preservation']['screen_pass'] for z in rows),'cases':len(rows),'contracts':contract,'response':levels},'cases':rows,'candidate_path':str(P/'allocation.dylib'),'conclusion':'See retained passband and reference residuals; unequalallocation is an intentional new topology, not transparent old-factor replacement. No CPU benefit inferred from shorter interpolation.','limits':['No wholeSDKwrapper, adaptiveceilings/state/AutoGain/outputtrim qualification or CPU/hardware/listening claim.','Fixedknee .7 and bounded diagnostic records only; not exhaustivefiniteinput guarantee.','Independent003longreference128delay/finitepassband; convergence does not rule out sharedfilterbias or upstreamcompressoralias.','Duplicatedmono metrics are not independentstereo evidence.','No shared API extension needed: reused exact pinned FIR mechanism; only sound-specific coefficient allocation changed.']}
write_json(A/'result.json',r)
print(json.dumps({'preservation':r['scalar_results']['preservation_passes'],'cases':len(rows),'contracts':contract,'quality8':[{'name':z['name'],'newrms':z['candidate_vs_long_reference_analytical96pad']['residual_rms_dbfs'],'base1rms':z['base1_vs_long_reference_analytical128pad']['residual_rms_dbfs']}for z in rows if z['factor']==8],'response':levels}))
