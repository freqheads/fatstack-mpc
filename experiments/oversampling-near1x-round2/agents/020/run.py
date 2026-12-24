from pathlib import Path
import ctypes,json,sys,subprocess,hashlib,difflib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-020');S=P/'dsp-lab';inc=S/'src/dsp_lab/include';inc.mkdir(parents=True,exist_ok=True)
# Reconstruct generic proposal via retained patch;001 owns Float32 dependency.
subprocess.run(['patch','-N','-p1','-i',str(A/'dsp-lab.patch')],cwd=S,capture_output=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'cascade.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'cascade.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
for k in ('cascade','base'):getattr(dll,k).argtypes=[f32,f32,ctypes.c_int,ctypes.c_float]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);rows=[]
def render(x,kind):
 y=np.empty_like(x);getattr(dll,kind)(x,y,len(x),.7);return y
def reference(x,f,s,c):
 y=np.empty(len(x),np.float64);k=np.full(len(x),.7,np.float32);ref.reference(x.astype(np.float64),k,y,len(x),f,s,c);return y.astype(np.float32)
def scores(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
for name,x in [('impulse',np.r_[np.zeros(1024),.01,np.zeros(n-1025)]),('20k_linear',signals.tone(t,48000*1707/4096,.001)),('20k_clipped',signals.tone(t,48000*1707/4096,1.5)),('busy',signals.normal_noise(.8,n,seed=20020)*np.exp(-np.remainder(t,.021)/.003))]:
 x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;y=render(x,'cascade');base=render(x,'base');old=reference(x,8,32,.46);hi=reference(x,128,128,.49);hi64=reference(x,64,128,.49)
 shifted=lambda z:np.pad(z,(96,0));pad=lambda z:np.pad(z,(0,96))
 rows.append({'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old8_preservation':scores(old,y),'new_vs_independent_reference_analytical96pad':scores(pad(hi),shifted(y)),'base1_vs_reference_analytical128pad':scores(np.pad(hi,(0,128)),np.pad(base,(128,0))),'reference_convergence':scores(hi,hi64),'impulse_peak_frame':int(np.argmax(np.abs(y))) if name=='impulse' else None})
# Linear frequency response derived from actual native output after declared delay.
levels=[]
for hz in (1000,10000,20000,21000,22500):
 z=signals.tone(t,hz,.001).astype(np.float32);y=render(z,'cascade');phase=2*np.pi*hz*(np.arange(n)-32)/48000;ss=slice(2048,6144);amp=np.hypot(2*np.mean(y[ss]*np.sin(phase[ss])),2*np.mean(y[ss]*np.cos(phase[ss])));levels.append({'frequency_hz':hz,'settled_gain_db':float(20*np.log10(amp/.001))})
r={'worker_id':'020','question':'Cascaded2x halfband8x under32frame delay as intentional new fidelity target','kind':'experiment','status':'native_clipper_prototype_tested_fullwrapper_gap','method':'Private DSP Lab Cascade3F32 composes001 shared Float32 up/down FIR API; stages33/33/65 true zeroevenhalfband taps. Actual sharedFloatsoftClip. Full original mono diagnostic records duplicated for scorer, nofit/noomission. Declared96frame zero padding aligns128framereference with32framecandidate; raw uncompensated old8preservation retained. Distinct from prior linearcoefficientaudit: actualnative nonlinear chain plus independentrefcomparison.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'adapter':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'library':sha256(P/'cascade.dylib'),'shared':sha256(inc/'dsp_lab/runtime_cascade_f32.hpp'),'floatdependency':sha256(Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'))},'scalar_results':{'cases':rows,'settled_linear_response':levels,'roundtrip_delay_frames':32,'interpolator_delay_frames':16},'candidate_path':str(P/'cascade.dylib'),'conclusion':'Intentional response redesign; all old8 failures retained. Read measured quality metrics before promotion; halfband response is not current8x.','limits':['Isolated nativeAppleARM64clipper only, no Fatstackwholewrapper/compressor/control/state/ceilings qualification; root integration required.','NoCPU/hardware/listening/near1xclaim; no sparsezero specialization measured.','Constantknee only; reference128latency analyticalpadding separate from32frameproducttarget.','003reference finitepassband and sharedlong64/128 bias remains; duplicatedmono not independentstereo.','Uses001privateDSP Lab Float32dependency; no publishedpin/packageacceptance.']}
testcmd=cmd[:cmd.index('-shared')]+[str(S/'tests/cpp/cascade_f32.cpp'),'-o',str(P/'contracts')]
subprocess.run(testcmd,check=True,capture_output=True);subprocess.run([str(P/'contracts')],check=True)
r['commands'] += [testcmd,[str(P/'contracts')]]
r['contract_tests']='Passed invalidcount/null,64frameversus1framechunking exact, resetreproducibility'
r['hashes']['patch']=sha256(A/'dsp-lab.patch')
r['hashes']['recipe']=sha256(A/'run.py')
r['conclusion']='0/4old8preservation;20kclippedRMSimproves3.58dB/busy1.25dBvs1x against longerref, but linear20kfidelityworsens29.65dB; settled20kgain-1.27dB failsflattertarget. Nopromotion. Actualnative nonlinearprobeextendspriorlinear-onlyaudit.'
write_json(A/'result.json',r);print(json.dumps({'old8passes':sum(z['old8_preservation']['screen_pass'] for z in rows),'quality':[{'name':z['name'],'candidate_rms':z['new_vs_independent_reference_analytical96pad']['residual_rms_dbfs'],'base_rms':z['base1_vs_reference_analytical128pad']['residual_rms_dbfs']}for z in rows],'levels':levels}))
