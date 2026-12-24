from pathlib import Path
import ctypes,json,sys,subprocess,hashlib,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-032');inc=P/'dsp-lab/src/dsp_lab/include';P.mkdir(exist_ok=True)
# Reconstruct private generic header from retained text, no shared checkout edits.
if not (inc/'dsp_lab/runtime_residual_adaa.hpp').exists():
 (inc/'dsp_lab').mkdir(parents=True,exist_ok=True);shutil.copy(A/'runtime_residual_adaa.hpp.txt',inc/'dsp_lab/runtime_residual_adaa.hpp')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'residual.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'residual.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.render.argtypes=[f32,f32,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int];lib.base.argtypes=[f32,f32,ctypes.c_int];assert lib.contracts()==0
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n)
def render(x,f=2,mode=2,chunk=37):
 y=np.empty_like(x);lib.render(x,y,len(x),f,mode,chunk);return y
def reference(x,f=128):
 y=np.empty(len(x),np.float64);ref.reference(x.astype(np.float64),np.full(len(x),.7,np.float32),y,len(x),f,128,.49);return y.astype(np.float32)
def scores(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
rows=[];raw={};contracts=[]
recipes=[('impulse',np.r_[np.zeros(1024),.01,np.zeros(n-1025)]),('20k_linear',signals.tone(t,20003.90625,.001)),('20k_clipped',signals.tone(t,20003.90625,1.5)),('two_tone',signals.tone(t,7139.0625,.9)+signals.tone(t,11003.90625,.9)),('alternating',1.5*np.where(np.arange(n)%2,1.,-1.)),('transient',np.r_[np.zeros(1024),np.array([3.,-2.,1.,-1.]),np.zeros(n-1028)])]
for name,x in recipes:
 x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;base=np.empty_like(x);lib.base(x,base,n);hi=reference(x);hi64=reference(x,64);old=render(x,8,0);direct2=render(x,2,0)
 for mode in [1,2]:
  y=render(x,2,mode);other=render(x,2,mode,1);contracts.append({'case':name,'mode':mode,'chunk1_vs37_exact':bool(np.array_equal(y.view(np.uint32),other.view(np.uint32)))})
  a=scores(np.pad(hi,(0,96)),np.pad(y,(96,0)));b=scores(np.pad(hi,(0,128)),np.pad(base,(128,0)))
  rows.append({'name':name,'mode':'unaligned_negative_control' if mode==1 else 'aligned_linear_residual','input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old8_preservation':scores(old,y),'direct2_preservation':scores(direct2,y),'vs_longref_integer96pad_only':a,'base1_vs_longref_128pad':b,'rms_improvement_over1x_db':b['residual_rms_dbfs']-a['residual_rms_dbfs'],'ref64_128_convergence':scores(hi,hi64),'output_peak':float(np.max(abs(y))),'impulse_peak_frame':int(np.argmax(abs(y))) if name=='impulse' else None});raw[f'{name}_{mode}']=y
 raw[name+'_input']=x;raw[name+'_longref']=hi
# Secondary stationary below-knee analytic phase/magnitude relative to old2; no fitted primary waveform.
response=[]
for hz in [1000,10000,20000]:
 x=signals.tone(t,hz,.001).astype(np.float32);z=render(x,2,0);y=render(x,2,2);s=slice(2048,6144);phasor=np.exp(-2j*np.pi*hz*np.arange(n)/48000);ratio=np.sum(y[s]*phasor[s])/np.sum(z[s]*phasor[s]);response.append({'hz':hz,'observed_ratio_magnitude_db':float(20*np.log10(abs(ratio))),'observed_phase_rad':float(np.angle(ratio)),'analytic_extra_delay_frames':.25,'analytic_ratio_gain_db':float(20*np.log10(abs(np.cos(2*np.pi*hz/48000/4))))})
np.savez(P/'raw.npz',**raw)
contract_cmd=['clang++','-std=c++17','-O1','-g','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),str(A/'contracts.cpp'),'-o',str(P/'contracts')]
subprocess.run(contract_cmd,check=True,capture_output=True);subprocess.run([str(P/'contracts')],check=True,capture_output=True)
r={'worker_id':'032','question':'2x residual ADAA with correctly aligned linear term, distinct from prior025 unaligned base1x','kind':'experiment','status':'isolated_native_redesign_rejected','method':'Private shared first-order residual divided difference plus aligned half-high-sample linear average, real scaled-tanh primitive via stable logcosh; actual shared Float/FMA softClip for direct baselines. Existing shared double FIR2x, support32, constantknee.7; no fitting/trimming. Aligned variant equals full ADAA in real arithmetic and exposes linear droop plus extra.25base-frame delay, not a transparent32frame replacement. Prior unaligned variant retained as negative control.','commands':[cmd,contract_cmd,[str(P/'contracts')],'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'binary':sha256(P/'residual.dylib'),'private_shared_header':sha256(inc/'dsp_lab/runtime_residual_adaa.hpp'),'shared_fir':sha256(Path(get_include())/'dsp_lab/runtime_fir.hpp'),'shared_actual_softclip':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'reference_binary':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'raw_local':sha256(P/'raw.npz'),'prior_failure':sha256(R/'experiments/adaptive-ceiling-swarm/agents/025/result.json')},'scalar_results':{'aligned_old8_screen_passes':sum(z['old8_preservation']['screen_pass'] for z in rows if z['mode']=='aligned_linear_residual'),'aligned_direct2_screen_passes':sum(z['direct2_preservation']['screen_pass'] for z in rows if z['mode']=='aligned_linear_residual'),'cases':rows,'linear_response':response,'chunk_contracts':contracts,'generic_contract':True,'asan_ubsan_contracts':'pass','initial_build_attempt':'First orchestration timeout1000ms terminated build; rerun with adequate bound succeeded; no result claimed from terminated attempt','filter_delay_frames':32,'extra_adaa_low_frequency_delay_frames':.25,'product32_contract_met':False},'candidate_path':str(P/'residual.dylib'),'conclusion':'Aligned residual removes the inconsistent current-sample linear branch, but becomes full first-order ADAA with extra quarter-base delay and HF droop. Preservation and quality tradeoffs retained; no promotion.','limits':['Isolated native Apple ARM64 constant-knee clipper, not full SDK/compressor/state/ceilings graph.','Primitive is real-valued scaled tanh; Float/FMA transfer rounding is not an exact antiderivative.','No CPU timing, MPC execution, listening or near1x claim.','003long reference finitepassband/sharedfilter and upstream alias limitations remain; integer96 padding leaves declared residual quarter-frame mismatch, no hidden phase fitting.','Duplicatedmono scoring is not independentstereo; dynamic-knee primitive semantics unqualified.']}
write_json(A/'result.json',r);print(json.dumps({'aligned_old8_passes':r['scalar_results']['aligned_old8_screen_passes'],'aligned_direct2_passes':r['scalar_results']['aligned_direct2_screen_passes'],'rows':[{'name':z['name'],'mode':z['mode'],'improvement':z['rms_improvement_over1x_db'],'peak':z['output_peak']}for z in rows],'response':response,'contracts':all(z['chunk1_vs37_exact']for z in contracts)}))
