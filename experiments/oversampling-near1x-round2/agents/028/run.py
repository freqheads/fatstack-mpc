from pathlib import Path
import ctypes,json,sys,subprocess,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-028');P.mkdir(exist_ok=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'unequal.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'unequal.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
lib.render.argtypes=[f32,f32,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int];lib.base.argtypes=[f32,f32,ctypes.c_int]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n)
def render(x,f,u=48,d=16,c=37):
 y=np.empty_like(x);lib.render(x,y,len(x),f,u,d,c);return y
def reference(x,f=128):
 y=np.empty(len(x),np.float64);ref.reference(x.astype(np.float64),np.full(len(x),.7,np.float32),y,len(x),f,128,.49);return y.astype(np.float32)
def scores(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
rows=[];raw={};contracts=[]
recipes=[('impulse',np.r_[np.zeros(1024),.01,np.zeros(n-1025)]),('20k_linear',signals.tone(t,48000*1707/4096,.001)),('20k_clipped',signals.tone(t,48000*1707/4096,1.5)),('two_tone',signals.tone(t,7139.0625,.9)+signals.tone(t,11003.90625,.9)),('alternating',1.5*np.where(np.arange(n)%2,1.,-1.))]
for name,x in recipes:
 x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;base=np.empty_like(x);lib.base(x,base,n);hi=reference(x);hi64=reference(x,64)
 for f in [4,8]:
  y=render(x,f);old=render(x,f,32,32);other=render(x,f,c=1);contracts.append({'case':name,'factor':f,'chunk1_vs37_exact':bool(np.array_equal(y.view(np.uint32),other.view(np.uint32)))})
  a=scores(np.pad(hi,(0,96)),np.pad(y,(96,0)));b=scores(np.pad(hi,(0,128)),np.pad(base,(128,0)))
  rows.append({'name':name,'factor':f,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old_samefactor_preservation':scores(old,y),'candidate_vs_longref_analytical96pad':a,'base1_vs_longref_analytical128pad':b,'rms_improvement_over1x_db':b['residual_rms_dbfs']-a['residual_rms_dbfs'],'ref64_128_convergence':scores(hi,hi64),'impulse_peak_frame':int(np.argmax(abs(y))) if name=='impulse' else None,'output_peak':float(np.max(abs(y)))})
  raw[f'{name}_{f}']=y
 raw[name+'_input']=x;raw[name+'_reference128']=hi
levels=[]
for f in [4,8]:
 for hz in [1000,10000,20000,21000,22500]:
  x=signals.tone(t,hz,.001).astype(np.float32);y=render(x,f);ph=2*np.pi*hz*(np.arange(n)-32)/48000;ss=slice(2048,6144);amp=np.hypot(2*np.mean(y[ss]*np.sin(ph[ss])),2*np.mean(y[ss]*np.cos(ph[ss])));levels.append({'factor':f,'hz':hz,'settled_gain_db':float(20*np.log10(amp/.001))})
np.savez(P/'raw.npz',**raw)
r={'worker_id':'028','question':'Longer48-base interpolator/shorter16-base decimator under32-frame sum delay','kind':'experiment','status':'isolated_native_candidate_tested','method':'Declared new filter objective in PLAN before rendering; same Blackman .46 cutoff recipe, unequal48/16 support vs32/32. Existing shared DSP Lab F64 FIR/polyphase/runtime softClip, strict contraction off. Whole original records startup/attacks/tails retained, mono duplicated only for scorer. No fit/gain normalization. Independent003long128clipper reference uses declared96-frame candidate padding;1x uses128 padding. Distinct from027shorter interpolator and020/021halfband cascades.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'binary':sha256(P/'unequal.dylib'),'shared_fir':sha256(Path(get_include())/'dsp_lab/runtime_fir.hpp'),'shared_dynamics':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'reference_binary':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'raw_local':sha256(P/'raw.npz')},'scalar_results':{'old_preservation_passes':sum(z['old_samefactor_preservation']['screen_pass'] for z in rows),'cases':rows,'linear_response':levels,'contracts':contracts,'roundtrip_delay_frames':32,'up_delay_frames':24,'down_delay_frames':8},'candidate_path':str(P/'unequal.dylib'),'conclusion':'0/10 old samefactor screens. Longer48/shorter16 loses34.46dB linear20kfidelity and4.20dB clipped20kfidelity versus1x against003longref; two-tone improves17.39dB andalternating29.37dB. Settled20kgain-2.348dB and22.5k-16.767dB. No promotion.','limits':['Isolated native AppleARM64 clipper, not whole Fatstack SDK/compressor/control/state/ceilings integration.','No CPU clocks/hardware/listening or near1x claim.','Constant knee .7 only; unequal support would require different knee alignment in a time-varying wrapper.','003long reference has finitepassband and shared64/128filter bias; duplicatedmono not independentstereo.','Existing generic DSP Lab APIs reused unchanged; no missing generic mechanism, therefore no new shared patch/API claimed.']}
write_json(A/'result.json',r)
print(json.dumps({'preservation':r['scalar_results']['old_preservation_passes'],'quality':[{'name':z['name'],'factor':z['factor'],'improvement_db':z['rms_improvement_over1x_db']}for z in rows],'levels':levels,'contracts_pass':all(z['chunk1_vs37_exact'] for z in contracts)}))
