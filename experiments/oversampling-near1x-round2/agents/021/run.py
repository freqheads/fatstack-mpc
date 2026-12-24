from pathlib import Path
import ctypes,json,sys,subprocess,difflib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-021');S=P/'dsp-lab';inc=S/'src/dsp_lab/include';inc.mkdir(parents=True,exist_ok=True)
subprocess.run(['patch','-N','-p1','-i',str(A/'dsp-lab.patch')],cwd=S,capture_output=True)
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include())]
cmd=flags+['-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'cascade.dylib')];subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'cascade.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
for k in ['cascade4','cascade8','base']:getattr(dll,k).argtypes=[f32,f32,ctypes.c_int,ctypes.c_float]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n)
def render(x,kind):
 y=np.empty_like(x);getattr(dll,kind)(x,y,len(x),.7);return y
def reference(x,f,s,c):
 y=np.empty(len(x),np.float64);k=np.full(len(x),.7,np.float32);ref.reference(x.astype(np.float64),k,y,len(x),f,s,c);return y.astype(np.float32)
def score(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
rows=[];levels=[]
for factor in [4,8]:
 for name,x in [('impulse',np.r_[np.zeros(1024),.01,np.zeros(n-1025)]),('20k_linear',signals.tone(t,48000*1707/4096,.001)),('20k_clipped',signals.tone(t,48000*1707/4096,1.5)),('busy',signals.normal_noise(.8,n,seed=21021)*np.exp(-np.remainder(t,.021)/.003))]:
  x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;y=render(x,'cascade'+str(factor));b=render(x,'base');old=reference(x,factor,32,.46);hi=reference(x,128,128,.49)
  rows.append({'factor':factor,'name':name,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'old_samefactor_preservation':score(old,y),'vs_long128_analytical96pad':score(np.pad(hi,(0,96)),np.pad(y,(96,0))),'base1_vs_long128_analytical128pad':score(np.pad(hi,(0,128)),np.pad(b,(128,0))),'impulse_peak_frame':int(np.argmax(np.abs(y))) if name=='impulse' else None})
 for hz in [1000,10000,20000,21000,22500]:
  x=signals.tone(t,hz,.001).astype(np.float32);y=render(x,'cascade'+str(factor));phase=2*np.pi*hz*(np.arange(n)-32)/48000;ss=slice(2048,6144);amp=np.hypot(2*np.mean(y[ss]*np.sin(phase[ss])),2*np.mean(y[ss]*np.cos(phase[ss])));levels.append({'factor':factor,'hz':hz,'gain_db':float(20*np.log10(amp/.001))})
commands=[cmd]
for mode in ['normal','sanitized']:
 c=flags+(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if mode=='sanitized' else [])+[str(S/'tests/cpp/cascade_stages_f32.cpp'),'-o',str(P/('contracts-'+mode))];subprocess.run(c,check=True,capture_output=True);subprocess.run([str(P/('contracts-'+mode))],check=True,capture_output=True);commands += [c,[str(P/('contracts-'+mode))]]
r={'worker_id':'021','question':'Unequal per-stage halfband allocation4x/8x at32-frame delay','kind':'experiment','status':'isolated_native_candidate_tested','method':'Declared intentional new response BEFORE render. Analytically transfer delay to critical firststage:4x49/33 and8x49/17/33, vs0208x33/33/65. Private genericDSP Lab CascadeStagesF32<2/3> with001F32kernels, actualFloat/FMAsoftClip. Whole original duplicatedmono records startup/attack/tails retained; nofit/normalization. Reference128delay compared via declared96padding, base1via128padding.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'adapter':sha256(A/'adapter.cpp'),'plan':sha256(A/'PLAN.json'),'patch':sha256(A/'dsp-lab.patch'),'library':sha256(P/'cascade.dylib'),'shared_header':sha256(inc/'dsp_lab/runtime_cascade_stages_f32.hpp'),'dependency001':sha256(Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'))},'scalar_results':{'records':rows,'linear_levels':levels,'old_samefactor_screen_passes':sum(q['old_samefactor_preservation']['screen_pass'] for q in rows),'roundtrip_delay':32,'contracts':'1/2/3stage chunk64vs1/reset/null/count allpass normal+ASANUBSAN'},'candidate_path':str(P/'cascade.dylib'),'limits':['Isolated nativeAppleARM64clipper only, notwholeSDKwrapper/graph/state/ceilings.','NoCPU/timing/hardware/listening or near1xclaim.','Reference003constantknee longfilter finitebias remains; upstreamcompressoralias notmodeled.','Duplicatedmono diagnostics notindependentstereo.','No SIMD sparsehalfbandzero specialization; fullsharedF32kernels. Privateproposals notpublished dependency.']}
r['conclusion']='Unequal allocation measurably changes response; all preservation failures retained. See linear_levels and full-record independentreference residuals; no promotion from these finite diagnostics.'
write_json(A/'result.json',r)
print(json.dumps({'preservation_passes':r['scalar_results']['old_samefactor_screen_passes'],'levels':levels,'quality':[{'factor':q['factor'],'name':q['name'],'vsref':q['vs_long128_analytical96pad']['residual_rms_dbfs'],'basevsref':q['base1_vs_long128_analytical128pad']['residual_rms_dbfs'],'impulse':q['impulse_peak_frame']} for q in rows]}))
