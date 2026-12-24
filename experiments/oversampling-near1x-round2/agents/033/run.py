from pathlib import Path
import ctypes,json,sys,subprocess,hashlib,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-033');inc=P/'dsp-lab/src/dsp_lab/include';(inc/'dsp_lab').mkdir(parents=True,exist_ok=True);shutil.copy2(A/'runtime_adaa1.hpp',inc/'dsp_lab/runtime_adaa1.hpp')
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include())]
commands=[base+['-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'adaa.dylib')],base+[str(A/'contracts.cpp'),'-o',str(P/'contracts')],base+['-fsanitize=address,undefined',str(A/'contracts.cpp'),'-o',str(P/'contracts-san')]]
for c in commands:subprocess.run(c,check=True,capture_output=True)
for exe in ['contracts','contracts-san']:subprocess.run([str(P/exe)],check=True,capture_output=True)
f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib=ctypes.CDLL(str(P/'adaa.dylib'));lib.render.argtypes=[f32,f32,ctypes.c_int,ctypes.c_int,ctypes.c_int];lib.antiderivative.argtypes=[ctypes.c_double,ctypes.c_double];lib.antiderivative.restype=ctypes.c_double;lib.value.argtypes=[ctypes.c_double,ctypes.c_double];lib.value.restype=ctypes.c_double
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=4096;t=signals.time_axis(48000,n)
def render(x,f=4,a=1):
 y=np.empty_like(x);lib.render(x,y,len(x),f,a);return y
def reference(x,f=128):
 y=np.empty(len(x),np.float64);ref.reference(x.astype(np.float64),np.full(len(x),.7,np.float32),y,len(x),f,128,.49);return y.astype(np.float32)
def score(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
rows=[];raw={}
for name,x in [('linear20k',signals.tone(t,20000,.001)),('clipped997',signals.tone(t,997,1.5)),('clipped20k',signals.tone(t,20000,1.5)),('two-tone',signals.tone(t,7139,.9)+signals.tone(t,11003,.9)),('alternating',np.where(np.arange(n)%2,1.5,-1.5))]:
 x=np.asarray(x,np.float32);x[:512]=0;x[-512:]=0;y=render(x);old8=render(x,8,0);b=np.asarray([lib.value(float(v),.7) for v in x],np.float32);hi=reference(x);hi64=reference(x,64)
 s=score(np.pad(hi,(0,96)),np.pad(y,(96,0)));bs=score(np.pad(hi,(0,128)),np.pad(b,(128,0)))
 rows.append({'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old8_preservation':score(old8,y),'candidate_vs003_analytical96pad':s,'base1_vs003_analytical128pad':bs,'rms_improvement_over1x_db':bs['residual_rms_dbfs']-s['residual_rms_dbfs'],'ref64_128_convergence':score(hi,hi64),'output_peak':float(np.max(abs(y)))})
 for k,v in [('input',x),('adaa',y),('old8',old8),('base1',b),('ref128',hi)]:raw[name+'_'+k]=v
# Whole-record direct4 versus ADAA difference isolates the changed primitive/delay.
x=np.zeros(n,np.float32);x[512]=.001;imp=render(x);linear=render(x,4,0);raw['impulse']=imp
freq=[]
for hz in [1000,10000,20000]:
 x=signals.tone(t,hz,.001).astype(np.float32);y=render(x);z=render(x,4,0);sl=slice(1024,3072);omega=2*np.pi*hz/48000;basis=np.exp(-1j*omega*np.arange(n)[sl]);ratio=np.sum(y[sl]*basis)/np.sum(z[sl]*basis);freq.append({'hz':hz,'observed_gain_delta_db':float(20*np.log10(abs(ratio))),'theoretical_adaa_gain_db':float(20*np.log10(np.cos(np.pi*hz/192000))),'observed_phase_delta_radians':float(np.angle(ratio)),'theoretical_phase_delta_radians':float(-omega*.125)})
# Derivative of analytic primitive against actual Float transfer; approximation distinction explicit.
errs=[]
for x in np.linspace(-3,3,10001):errs.append(abs((lib.antiderivative(float(x+1e-5),.7)-lib.antiderivative(float(x-1e-5),.7))/2e-5-lib.value(float(x),.7)))
np.savez(P/'raw.npz',**raw)
r={'worker_id':'033','question':'4x first-order ADAA of actual shifted/scaled tanh with stable logcosh primitive','kind':'experiment','status':'isolated_native_candidate_rejected','method':'Full curve divided-difference antiderivative, unlike prior residual-only ADAA. Native Apple ARM64 strict contraction-off shared F64 FIR interpolation/decimation and production Float curve midpoint fallback. Real-valued analytic primitive parameterized by knee; Float/FMA law approximation explicit. Original complete mono diagnostics duplicated for stereo metrics, no fitting/trimming/normalization. 32 FIR plus0.125 ADAA base-frame linear delay, not product compliant. Declared analytical96 reference pad leaves0.125 extra untouched.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'shared_proposal':sha256(A/'runtime_adaa1.hpp'),'shared_fir':sha256(Path(get_include())/'dsp_lab/runtime_fir.hpp'),'shared_clip':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'binary':sha256(P/'adaa.dylib'),'reference':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'raw_local':sha256(P/'raw.npz')},'scalar_results':{'cases':rows,'preservation_passes':sum(z['old8_preservation']['screen_pass'] for z in rows),'linear_frequency':freq,'primitive_finite_difference_max_abs':max(errs),'normal_and_sanitized_contracts':'35linear/divided-difference +2logcosh assertions pass','impulse_peak_frame':int(np.argmax(abs(imp))),'linear_extra_delay_frames':.125,'reported_product_compatibility':False},'candidate_path':str(P/'adaa.dylib'),'conclusion':'Changing from2x to4x halves aperture delay and reduces droop but first-order ADAA changes delay and linear magnitude even below knee; not a32-frame product replacement. Retained whole-record failures and independent-reference scores require no tolerance relaxation.','limits':['Isolated native constant-knee clipper, not whole Fatstack wrapper/controls/state/ceilings.','No CPU clocks, listening, actual MPC/ARM execution or near1x claim.','Analytic primitive is real-valued scaled tanh; not exact antiderivative of stepped Float/FMA implementation.','003reference limited finitepassband/shared64/128bias; mono duplication not independent stereo.','No fractional compensation fitted or applied; remaining0.125 delay intentionally retained in raw comparison.','Time-varying knee and huge/nonfinite inputs not qualified; midpoint cancellation threshold is explicit approximation.']}
write_json(A/'result.json',r);print(json.dumps({'passes':r['scalar_results']['preservation_passes'],'quality':[(z['name'],z['rms_improvement_over1x_db'])for z in rows],'frequency':freq,'derivative_max':max(errs)}))

# Retain factor-specific scope and blocked SDK integration on every reconstruction.
extra=json.loads((A/'annotations.json').read_text())
r['method']+=extra.pop('method_extra');r['limits'].append(extra.pop('limits_extra'));r.update(extra)
r['hashes'].update({'recipe':sha256(A/'run.py'),'annotations':sha256(A/'annotations.json'),'contracts_source':sha256(A/'contracts.cpp'),'contracts_binary':sha256(P/'contracts'),'sanitized_contracts_binary':sha256(P/'contracts-san')})
write_json(A/'result.json',r)
