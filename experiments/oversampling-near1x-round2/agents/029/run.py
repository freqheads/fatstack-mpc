from pathlib import Path
import ctypes,sys,subprocess,importlib.util,difflib,json,hashlib
import numpy as np
from scipy.signal import freqz,group_delay
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-029');P.mkdir(exist_ok=True)
module=P/'dsp-lab/src/dsp_lab/experimental_minimum_phase.py'
# Retained shared proposal reconstructs the private module, never a plugin-local copy.
if not module.exists():
 text=(A/'minimum-phase-dsp-lab.patch').read_text();module.parent.mkdir(parents=True,exist_ok=True);module.write_text(''.join(line[1:] for line in text.splitlines(keepends=True) if line.startswith('+') and not line.startswith('+++')))
spec=importlib.util.spec_from_file_location('dsp_lab.experimental_minimum_phase',module);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'minimum.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'minimum.dylib'));p32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');p64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.render.argtypes=[p32,p32,ctypes.c_int,ctypes.c_int,p64,ctypes.c_int,ctypes.c_int,ctypes.c_int];lib.base.argtypes=[p32,p32,ctypes.c_int]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[p64,p32,p64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
def sha256_bytes(x): return hashlib.sha256(x.tobytes()).hexdigest()
n=8192;t=signals.time_axis(48000,n)
def score(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
def render(x,f,c,pad,chunk=37):
 y=np.empty_like(x);lib.render(x,y,len(x),f,np.ascontiguousarray(c),len(c),pad,chunk);return y
rows=[];responses=[];contracts=[];raw={}
for f in [2,4,8]:
 k=np.arange(32*f+1);v=k-16*f;linear=np.sinc(2*.46/f*v)*2*.46/f*np.blackman(len(k));linear/=linear.sum();c=m.minimum_phase_fir(linear);combined=np.convolve(c*f,c)[::f];peak=int(np.argmax(abs(combined)));pad=32-peak;assert pad>=0
 w,h=freqz(c,worN=np.asarray([1000,10000,20000,22500])*2*np.pi/(48000*f));_,oldh=freqz(linear,worN=w);_,gd=group_delay((c,[1]),w=w)
 phase=np.angle(h*h*np.exp(-1j*w*f*pad)*np.exp(1j*w*f*32));wet=np.abs(h*h);mix=np.abs((1+h*h*np.exp(-1j*w*f*pad)*np.exp(1j*w*f*32))/2)
 responses.extend({'factor':f,'hz':hz,'padding':pad,'analytical_filter_peak':peak,'roundtrip_groupdelay_frames':float(2*g/f+pad),'wet_magnitude_db':float(20*np.log10(max(abs(z),1e-30))),'wet_phase_vs32_radians':float(ph),'mix50_gain_vs_delayed_dry_db':float(20*np.log10(max(mx,1e-30))),'magnitude_change_vs_linear_db':float(40*np.log10(abs(a/b)))} for hz,g,z,ph,mx,a,b in zip([1000,10000,20000,22500],gd,wet,phase,mix,h,oldh))
 for name,x in [('impulse',np.r_[np.zeros(1024),.001,np.zeros(n-1025)]),('1k_linear',signals.tone(t,1000,.001)),('10k_linear',signals.tone(t,10000,.001)),('20k_linear',signals.tone(t,20000,.001)),('20k_clipped',signals.tone(t,20000,1.5)),('two_tone',signals.tone(t,7139,.9)+signals.tone(t,11003,.9))]:
  x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;y=render(x,f,c,pad);old=render(x,f,linear,0);one=np.empty_like(x);lib.base(x,one,n);h128=np.empty(n,np.float64);ref.reference(x.astype(np.float64),np.full(n,.7,np.float32),h128,n,128,128,.49)
  cc=render(x,f,c,pad,1);contracts.append(bool(np.array_equal(y.view(np.uint32),cc.view(np.uint32))))
  a=score(np.pad(h128.astype(np.float32),(0,96)),np.pad(y,(96,0)));b=score(np.pad(h128.astype(np.float32),(0,128)),np.pad(one,(128,0)))
  rows.append({'case':name,'factor':f,'input_hash':sha256_bytes(x),'preservation':score(old,y),'reference_declared96padding':a,'base1_reference128padding':b,'rms_improvement_over1x_db':b['residual_rms_dbfs']-a['residual_rms_dbfs'],'impulse_peak':int(np.argmax(abs(y))) if name=='impulse' else None});raw[name+str(f)]=y
np.savez(P/'raw.npz',**raw)
# Generic API contracts: shape/DC preservation and explicit invalid-input rejection.
api=[]
for f in [2,4,8]:
 x=np.hanning(32*f+1);y=m.minimum_phase_fir(x);api.append(len(x)==len(y) and np.isfinite(y).all() and abs(x.sum()-y.sum())<1e-10)
for bad in [[1,2],[0,0,0],[1,float('nan'),1]]:
 try:m.minimum_phase_fir(bad);api.append(False)
 except ValueError:api.append(True)
(A/'minimum-phase-dsp-lab.patch').write_text(''.join(difflib.unified_diff([],module.read_text().splitlines(keepends=True),fromfile='/dev/null',tofile='b/src/dsp_lab/experimental_minimum_phase.py')))
write_json(A/'result.json',{'worker_id':'029','question':'Minimum-phase FIR oversampling with explicit padding and dry/wet phase fidelity','kind':'experiment','status':'isolated_native_counterexample','method':'Declared same-length homomorphic minimum-phase FIR target before rendering; original magnitude approximate, phase intentionally changed. Analytical coefficient convolution peak determines fixed padding, no audio fit. Existing shared F64 FIRs and actual Float softClip; private DSP Lab offline design extension. Complete original records and separate declared reference96padding.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'shared_proposal':sha256(module),'binary':sha256(P/'minimum.dylib'),'raw_local':sha256(P/'raw.npz')},'scalar_results':{'preservation_passes':sum(z['preservation']['screen_pass'] for z in rows),'cases':len(rows),'rows':rows,'response':responses,'chunk_contracts':contracts,'shared_api_contracts':[bool(z) for z in api]},'candidate_path':str(P/'minimum.dylib'),'conclusion':'Analytical impulse peak can be padded to32 but frequency-dependent group delay and dry/wet phase prevent claiming32frame transparent replacement. No promotion.','limits':['Isolated native AppleARM64 clipper; not full wrapper/ceilings/state or actual MPC.','Constant knee .7, duplicatedmono metrics, synthetic numeric diagnostics only.','Reference128 and declared96padding do not remove minimum-phase frequency-dependent phase mismatch; all raw preservation failures retained.','Offline SciPy1.18.1 minimum-phase approximation uses optional dependency; no generic C++ minimum-phase implementation claimed.','No CPU timings, hearing or near1x claim.']})
print(json.dumps({'preservation':sum(z['preservation']['screen_pass'] for z in rows),'contracts':all(contracts+api),'response':responses}))
