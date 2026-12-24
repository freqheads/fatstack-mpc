from pathlib import Path
import json,sys,ctypes,subprocess,importlib.util,hashlib
import numpy as np
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
from dsp_lab import signals
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-085');P.mkdir(exist_ok=True)
command=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r2-001/src','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-shared','-dynamiclib',str(A/'capture.cpp'),'-o',str(P/'capture.dylib')]
subprocess.run(command,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'capture.dylib'));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dll.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int];dll.clip.argtypes=[ctypes.c_float,ctypes.c_float];dll.clip.restype=ctypes.c_float;dll.multiply.argtypes=[ctypes.c_float,ctypes.c_float];dll.multiply.restype=ctypes.c_float;dll.postgain.restype=ctypes.c_float
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('cpu_recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
def render(x,k,f=32):
 x=np.ascontiguousarray(x,dtype=np.float64);k=np.ascontiguousarray(k,dtype=np.float32);y=np.empty_like(x);ref.reference(x,k,y,len(x),f,128,.49);return y
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000);out=np.empty((len(x),8),np.float64);dll.capture(x,len(x),*controls,out,0);np.save(P/(name+'-capture.npy'),out)
 # Exact reconstruction is deliberately via the actual same Float primitives.
 reconstructed=np.empty((len(x),2),np.float32)
 for n,p in enumerate(out):
  for c in range(2):
   v=dll.clip(float(p[c]),float(p[2])) if p[6] else p[c]
   if p[7]:v=dll.multiply(v,dll.postgain())
   reconstructed[n,c]=v*p[3]
 y0=out[:,4:6].astype(np.float32);unequal=int(np.count_nonzero(y0.view(np.uint32)!=reconstructed.view(np.uint32)))
 clip1=np.empty((len(x),2),np.float32)
 for n,p in enumerate(out):
  for c in range(2):clip1[n,c]=dll.clip(p[c],p[2]) if p[6] else p[c]
 high=[];middle=[]
 for c in range(2):
  high.append(render(out[:,c],out[:,2],64));middle.append(render(out[:,c],out[:,2],32))
 high=np.column_stack(high).astype(np.float32);middle=np.column_stack(middle).astype(np.float32)
 np.save(P/(name+'-long64.npy'),high)
 # Analytical128delay for zero-latency capturedclip1; all samples kept via padding.
 delayed=np.pad(clip1,((128,0),(0,0)));padded=np.pad(high,((0,128),(0,0)))
 rows.append({'name':name,'controls':controls,'frames':len(x),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'capture_path':str(P/(name+'-capture.npy')),'capture_sha256':sha256(P/(name+'-capture.npy')),'reference_path':str(P/(name+'-long64.npy')),'reference_sha256':sha256(P/(name+'-long64.npy')),'observer_reconstruction_unequal_words':unequal,'knee_minmax':[float(out[:,2].min()),float(out[:,2].max())],'gain_minmax':[float(out[:,3].min()),float(out[:,3].max())],'limiter_peak':float(abs(out[:,:2]).max()),'nonlinear_samples':int(np.count_nonzero(abs(out[:,:2])>out[:,2:3])),'long32_to64_convergence':study.score(high,middle,48000),'raw_uncompensated_1x_vs_long64':study.score(high,clip1,48000),'analytical128delay_1x_vs_long64':study.score(padded,delayed,48000)})
 wrapper,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,128,controls,'1x')
 core_delay32=np.pad(y0,((32,0),(0,0)))[:len(x)]
 rows[-1]['actual_wrapper1x_vs_observer_analytical32delay']=study.score(wrapper,core_delay32,48000)
 print(name,unequal,rows[-1]['long32_to64_convergence']['residual_rms_dbfs'],flush=True)
# Variable metadata check uses actual smoothedcontrols on complete busyinput.
x,controls=recipe.workload('busy_transients',48000);out=np.empty((len(x),8),np.float64);dll.capture(x,len(x),*controls,out,1);np.save(P/'automated-capture.npy',out)
y32=render(out[:,0],out[:,2],32);y64=render(out[:,0],out[:,2],64)
automation={'capture_path':str(P/'automated-capture.npy'),'sha256':sha256(P/'automated-capture.npy'),'knee_minmax':[float(out[:,2].min()),float(out[:,2].max())],'gain_minmax':[float(out[:,3].min()),float(out[:,3].max())],'events_frames':[25600,51200],'convergence':study.score(np.column_stack([y64,y64]).astype(np.float32),np.column_stack([y32,y32]).astype(np.float32),48000)}
# Independent linear DC/impulse/Nyquist checks; constantknee andtinyinput.
checks=[]
for name in ['dc','impulse','nyquist']:
 n=8192;k=np.full(n,.7,np.float32);x=np.full(n,.001) if name=='dc' else np.zeros(n)
 if name=='impulse':x[1024]=.001
 if name=='nyquist':x=.001*(-1.)**np.arange(n)
 y=render(x,k,64);expected=np.pad(x,(128,0))[:n]
 checks.append({'name':name,'whole_error_rms_dbfs':db(rms(y-expected)),'settled_gain_db':db(rms(y[4096:])/rms(expected[4096:])) if name!='impulse' else None,'impulse_peak_frame':int(np.argmax(abs(y))) if name=='impulse' else None,'scope':'Nyquist attenuation is retained as a reference limitation; impulse is bandlimited, notpure delay.'})
result={'worker_id':'085','question':'Actuallimiterstream metadata and improvedreference applicability','kind':'experiment','status':'captured_and_tested','method':'Actual unmodified001FatstackCore observer with nativeAppleARM64 strictFP; exact four CPUinputs/controls at128callbacks. Existing sharedFir/reference/metrics/provenance used; Fatstack-specific observer ABI only, no newgenericmechanism. Capturedinput/knee/outputgain/activity/output; nofitting. Longreference128delay, analytical128padding vszerolatencycore (futureproduct32 difference96), rawuncompensatedretained.','commands':[command,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'capture.cpp'),'recipe':sha256(A/'run.py'),'binary':sha256(P/'capture.dylib'),'core':sha256(Path('/private/tmp/fatstack-r2-001/src/FatstackCore.h')),'reference':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'PLAN':sha256(A/'PLAN.json')},'scalar_results':{'cohorts':len(rows),'actual_wrapper1x_exact_cases':sum(r['actual_wrapper1x_vs_observer_analytical32delay']['unequal_float_words']==0 for r in rows),'exact_observer_reconstruction_cases':sum(r['observer_reconstruction_unequal_words']==0 for r in rows),'long32_to64_convergence_passes':sum(r['long32_to64_convergence']['screen_pass'] for r in rows)},'cases':rows,'variable_metadata':automation,'reference_checks':checks,'candidate_path':str(P/'capture.dylib'),'conclusion':'Actual limiter streams and dynamic metadata now captured with exact primitive reconstruction. Independentreference canconsume these streams; retainedconvergence and passbandlimitations mustgovernuse.','limits':['No CPU/hardware/listening. Nativecore observer notcompleteSDKwrapper capture; wrapperoutputtrim/AutoGain/Mix/state notqualified.','Longreference32/64 convergence diagnostic not128convergence orindependent mathematicalproof. FIRbiascanremain; Nyquistattenuation intentional/retained.','Clipperreference cannot remove upstreambasefilter/compressor alias; scoresnotfullpluginqualityacceptance.','Variable metadata interpolation qualification is finitecohort only; no abruptallkneeproof.','Analyticaldelaypaddingisexplicit; productlatencyremains32. No postreferenceoutputgain reconstruction claimed underdynamicgain.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
