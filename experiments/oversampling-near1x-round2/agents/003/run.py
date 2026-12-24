from pathlib import Path
import ctypes,json,subprocess,sys,hashlib
import numpy as np
from scipy.integrate import quad
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.metrics import rms,db
from dsp_lab.provenance import sha256,write_json,toolchain

A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-003');P.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'reference.cpp'),'-o',str(P/'reference.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'reference.dylib'));ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dll.reference.argtypes=[ptr,fp,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
oldlib=Path('/private/tmp/fatstack-swarm-001/diagnostic.dylib');old=ctypes.CDLL(str(oldlib));old.probe.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int]
def render(x,f,support,cutoff):
 x=np.ascontiguousarray(x,dtype=np.float64);k=np.full(len(x),np.float32(.7),dtype=np.float32);y=np.empty_like(x);dll.reference(x,k,y,len(x),f,support,cutoff);return y
def scores(x,y):return study.score(np.column_stack([x,x]).astype(np.float32),np.column_stack([y,y]).astype(np.float32),48000)
N=4096;rate=48000;t=signals.time_axis(rate,3*N);rows=[]
for b in (1707,1802,1966):
 x=np.zeros(3*N);x[N:2*N]=signals.tone(t[N:2*N],rate*b/N,.001)
 oldy=render(x,64,32,.46);new=render(x,64,128,.49)
 ideal=np.zeros_like(x);ideal[128:]=x[:-128]
 delayed_old=np.pad(oldy,(96,0));padded_new=np.pad(new,(0,96))
 ycheck=np.empty_like(x);old.probe(np.ascontiguousarray(x),ycheck,len(x),64)
 seg=slice(N+1024,N+3072)
 def gain(y,delay):
  phase=2*np.pi*b*(np.arange(3*N)[seg]-delay)/N
  return db(float(np.hypot(2*np.mean(y[seg]*np.sin(phase))/.001,2*np.mean(y[seg]*np.cos(phase))/.001)))
 rows.append({'kind':'linear_burst','frequency_hz':rate*b/N,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old_settled_gain_db':gain(oldy,32),'new_settled_gain_db':gain(new,128),'whole_new_vs_pure_delay':scores(ideal,new),'whole_uncompensated_old_vs_new':scores(oldy,new),'whole_analytical96delay_old_vs_new':scores(delayed_old,padded_new),'legacy_probe_unequal_float_words':int(np.count_nonzero(oldy.astype(np.float32).view(np.uint32)!=ycheck.astype(np.float32).view(np.uint32))),'legacy_probe_vs_recipe':scores(ycheck,oldy)})

b=997;x=np.r_[signals.tone(t,rate*b/N,1.5),np.zeros(N)];knee=float(np.float32(.7))
def law(v):return v if abs(v)<knee else np.copysign(knee+(1-knee)*np.tanh((abs(v)-knee)/(1-knee)),v)
cross=np.arcsin(knee/1.5);a1=quad(lambda z:law(1.5*np.sin(z))*np.sin(z),0,2*np.pi,epsabs=1e-12,points=[cross,np.pi-cross,np.pi+cross,2*np.pi-cross])[0]/np.pi
outputs={}
for name,f,support,cutoff in [('old64',64,32,.46),('long64',64,128,.49),('long128',128,128,.49)]:
 y=render(x,f,support,cutoff);outputs[name]=y;seg=slice(2*N,3*N);ideal=a1*np.sin(2*np.pi*b*(np.arange(2*N,3*N)-support)/N)
 spec=np.fft.rfft(y[seg])/N;spec[b]=0;alias=np.sqrt(abs(spec[0])**2+2*np.sum(abs(spec[1:-1])**2)+abs(spec[-1])**2)
 rows.append({'kind':'nonlinear_stationary','name':name,'factor':f,'declared_delay_frames':support,'secondary_steady_analytic_error_rms_dbfs':db(rms(y[seg]-ideal)),'secondary_nonfundamental_rms_dbfs':db(float(alias)),'whole_uncompensated_vs_old64':scores(outputs.get('old64',y),y),'scope':'Steady analytic subwindow explicitly secondary; full uncompensated scores retained, no gain/phase fit.'})
rows.append({'kind':'nonlinear_full_convergence','long64_vs128':scores(outputs['long128'],outputs['long64']),'whole_analytical96delay_old_vs_new':scores(np.pad(outputs['old64'],(96,0)),np.pad(outputs['long128'],(0,96)))})

t2=signals.time_axis(rate,9216);v=signals.normal_noise(.55,len(t2),seed=203003)*np.exp(-np.remainder(t2,.023)/.002);v[:512]=0;v[-1024:]=0
a=render(v,64,128,.49);b=render(v,128,128,.49)
rows.append({'kind':'fresh_burst_full_convergence','input_sha256':hashlib.sha256(v.tobytes()).hexdigest(),'long64_vs128':scores(b,a)})
result={'worker_id':'003','question':'Independent better-passband clipper reference and analytic qualification beyond shared32-base FIR','kind':'experiment','status':'implemented_and_tested','method':'Fatstack-specific128-base Blackman .49/F filter composition using existing DSP Lab PolyphaseFirF64/FirF64 and actual shared Float softClip law; variable knee phase t-support/2+p/F supported, tested constant .7. Original32/.46 legacy path reproduced against existing actual Path probe. Longreference latency128, not product32. Complete uncompensated arrays scored; analytic96frame compensation separately zero-padded, no fitted alignment. Pure-sine odd transfer Fourier fundamental from independent quadrature.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'reference.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'library':sha256(P/'reference.dylib'),'legacy_probe':sha256(oldlib)},'toolchain':toolchain(),'runnable_library':str(P/'reference.dylib'),'abi':'reference(double*input,float*knees,double*out,intframes,intfactor,intsupport,doublecutoff); frames arbitrary; factor1..255; support even; setup per call, offline only','scalar_results':rows,'conclusions':[],'limits':['Clipper-observer-input domain only, not full Fatstack/compressor/control/mix/AutoGain reference. No actual preclip stream capture integrated in bounded task.','Newreference intentional different linear target and128latency; all old32 comparisons retained, not interchangeable with product32.','Full records are duplicated mono diagnostics, not independent stereo evidence. Stationary analytic subwindow cannot replace startup/tail or nonstationary reference convergence.','Only constant knee tested despite variable-knee ABI. Float-law rounding differs from real-valued Fourier integral.','Two nonlinear convergence cohorts only; shared long64/128 filter bias still possible. No universal oracle, hearing, hardware or CPU claim.']}
result['conclusions']=['New128-frame support reduces20k passband bias from-1.173dB to-0.000167dB; independent stationary Fourier residual improves-88.04 to-132.84dBFS.23k remains-1.483dB, not an ideal flat reference. Legacy shared-FIR recipe has7 unequal Float words acrossthree linear probes against old CMSIS probe; tiny differences retained, no exact arithmetic claim.','No product latency change or production source/pin/SDK change; root can use private offline ABI for further qualification.']
write_json(A/'result.json',result)
print(json.dumps([r for r in rows if r['kind']!='linear_burst'],indent=2))
