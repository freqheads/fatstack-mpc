from pathlib import Path
import ctypes,json,sys,subprocess
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.metrics import rms,db
A=Path(__file__).resolve().parent; ROOT=A.parents[3]; P=Path('/private/tmp/fatstack-r2-034');P.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
cpp=P/'split.cpp';cpp.write_text('''#include <dsp_lab/runtime_dynamics.hpp>
extern "C" void curves(const float*a,const float*b,float*y,float*z,int n,float knee){for(int i=0;i<n;i++){y[i]=dsp_lab::runtime::softClip(a[i]+b[i],knee);z[i]=dsp_lab::runtime::softClip(a[i],knee)+dsp_lab::runtime::softClip(b[i],knee);}}
''')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-shared','-dynamiclib',str(cpp),'-o',str(P/'split.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'split.dylib'));ptr=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.curves.argtypes=[ptr,ptr,ptr,ptr,ctypes.c_int,ctypes.c_float]
def curve(a,b):
 a=np.ascontiguousarray(a,dtype=np.float32);b=np.ascontiguousarray(b,dtype=np.float32);y=np.empty_like(a);z=np.empty_like(a);lib.curves(a,b,y,z,len(a),.7);return y,z
N=8192;FS=48000
# Coherent bins 512=3k, 2560/3 is avoided: 853=4998Hz. 2*512-853=171=>1001.95Hz.
cases=[('crossband_knee',512,853,.6),('both_nonlinear',256,1621,1.2),('linear_control',512,853,.1)]
rows=[];raw={};hashes={}
for name,b1,b2,amp in cases:
 t=signals.time_axis(FS,N);a=signals.tone(t,FS*b1/N,amp);b=signals.tone(t,FS*b2/N,amp)
 env=np.ones(N);env[:512]=0;env[512:1024]=.5-.5*np.cos(np.linspace(0,np.pi,512));env[-1024:]=0;env[-1536:-1024]=.5+.5*np.cos(np.linspace(0,np.pi,512))
 # Different right-channel sign establishes cross-band cancellation behavior.
 left,split_left=curve(a*env,b*env);right,split_right=curve(a*env,-b*env)
 full=signals.stereo(left,right).astype(np.float32);split=signals.stereo(split_left,split_right).astype(np.float32)
 metrics=study.score(full,split,FS)
 periodic,periodic_split=curve(a,b)
 refs=[]
 for factor in [64,128]:
  th=signals.time_axis(FS*factor,N*factor);ah=signals.tone(th,FS*b1/N,amp);bh=signals.tone(th,FS*b2/N,amp);yh,zh=curve(ah,bh)
  # Independent periodic Fourier ideal lowpass, no production FIR. Preserve raw refs locally.
  low=np.fft.rfft(yh)/(N*factor);low=low[:N//2+1].copy();low[-1]=0;ref=np.fft.irfft(low,n=N)*N;refs.append(ref);raw[f'{name}_reference{factor}']=ref
 ref64,ref128=refs
 d=lambda x:float(db(rms(x)))
 mixed=abs(2*b1-b2);spec_full=np.fft.rfft(periodic)/N;spec_split=np.fft.rfft(periodic_split)/N
 row={'name':name,'frequencies_hz':[FS*b1/N,FS*b2/N],'band_amplitude':amp,'complete_stereo_metrics':metrics,'input_hashes':{'low':__import__('hashlib').sha256(np.asarray(a*env,dtype=np.float32).tobytes()).hexdigest(),'high':__import__('hashlib').sha256(np.asarray(b*env,dtype=np.float32).tobytes()).hexdigest()},'secondary_periodic':{'mixed_frequency_hz':FS*mixed/N,'full_mixed_amplitude_dbfs':float(db(2*abs(spec_full[mixed]))),'split_mixed_amplitude_dbfs':float(db(2*abs(spec_split[mixed]))),'direct_full_vs_ideal128_rms_dbfs':d(periodic-ref128),'split_vs_ideal128_rms_dbfs':d(periodic_split-ref128),'reference64_vs128_rms_dbfs':d(ref64-ref128),'scope':'Periodic secondary record, no startup/tail qualification; analytic input plus actual Float shared curve and ideal Fourier lowpass. Not same output as product FIR.'}}
 rows.append(row);raw[f'{name}_full']=full;raw[f'{name}_split']=split
np.savez(P/'raw-records.npz',**raw)
assert rows[-1]['complete_stereo_metrics']['unequal_float_words']==0
(A/'API.md').write_text('No new generic mechanism or API was required. Native thin topology adapter calls pinned DSP Lab runtime::softClip<float>(input,knee) for each exact separated component and their sum; Float/FMA behavior and finite-saturation semantics are inherited. Signals, metrics, provenance and score adapter reuse maintained DSP Lab/Fatstack APIs. No shared code changes or patch are proposed. Independent ideal separator is a generous counterexample assumption, not an implemented crossover. Reconstruction: run.py under the experiment interpreter.\n')
result={'worker_id':'034','question':'Split-band nonlinear shortcut missing cross-band IMD','kind':'experiment','status':'actual_counterexample_rejects_independent_band_clipping','method':'Native AppleARM64 isolated actual sharedFloat/FMAsoftClip: ideal exact split, clip bands independently then sum versus fullband. Full8192frame stereo startup/attacks/tails records; independent periodic64/128 idealFourier references secondary. No fitted normalization/alignment.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.md'),'native_source':sha256(cpp),'binary':sha256(P/'split.dylib'),'production_curve':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'raw_local':sha256(P/'raw-records.npz')},'scalar_results':rows,'conclusion':'Independent per-band clipping omits cross-band intermodulation even with perfect input separation. Below-knee individual bands can sum into the nonlinear knee, so evaluating each alone incorrectly keeps the total linear. Rejected as a transparent full-band shortcut.','limits':['Isolated native clipper topology, not full Fatstack SDK wrapper, 32frame latency, adaptive ceilings or legacy state integration.','No actual crossover/filter implementation; perfect separator assumption is deliberately favorable to shortcut.','Periodic idealFourier reference is independent of product FIR but not a continuous-time or dynamic-knee oracle.64/128 convergence is only bounded evidence.','No CPU timings, hardware execution, music/listening or hearing-threshold claim.','No new generic API/patch needed: all generic mechanisms reuse existing DSP Lab; topology is Fatstack-specific.'],'candidate_path':str(P/'split.dylib'),'toolchain':toolchain()}
write_json(A/'result.json',result)
print(json.dumps({'screens':[r['complete_stereo_metrics']['screen_pass'] for r in rows],'rows':[{k:v for k,v in r.items() if k not in ['complete_stereo_metrics','input_hashes']} for r in rows]},indent=2))
