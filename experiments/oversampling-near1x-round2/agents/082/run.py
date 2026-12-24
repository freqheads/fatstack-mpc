from pathlib import Path
import sys,ctypes,subprocess,json,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.metrics import rms,db
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-082')
import dsp_lab;dsp_lab.__path__.insert(0,str(P/'dsp-lab/src/dsp_lab'))
from dsp_lab.periodic_oracle import odd_sine_coefficients,synthesize
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'float.cpp'),'-o',str(P/'float.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
f=ctypes.CDLL(str(P/'float.dylib'));f.law.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_float]
rpath=Path('/private/tmp/fatstack-r2-003/reference.dylib');r=ctypes.CDLL(str(rpath));r.reference.argtypes=[ptr,fp,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
k=float(np.float32(.7));amp=1.5;cross=np.arcsin(k/amp)
def transfer(t):
 v=amp*np.sin(t);return v if abs(v)<k else np.copysign(k+(1-k)*np.tanh((abs(v)-k)/(1-k)),v)
h,c,err=odd_sine_coefficients(transfer,511,breakpoints=[cross,np.pi-cross])
phase=2*np.pi*np.arange(1<<18)/(1<<18);x=amp*np.sin(phase);yf=np.empty_like(x);f.law(x,yf,len(x),k);yr=np.where(abs(x)<k,x,np.sign(x)*(k+(1-k)*np.tanh((abs(x)-k)/(1-k))))
floatqual={'rms_dbfs':db(rms(yf-yr)),'peak':float(np.max(abs(yf-yr))),'coefficient_max_abs_error':float(np.max(abs((-2*np.fft.rfft(yf).imag/len(yf))[h]-c)))}
rows=[];N=2048
for b in (127,853):
 t=signals.time_axis(48000,3*N);x=np.ascontiguousarray(signals.tone(t,48000*b/N,amp));knees=np.full(len(x),k,np.float32);ph=2*np.pi*b*np.arange(N)/N
 direct=np.empty(N);f.law(np.ascontiguousarray(x[2*N:]),direct,N,k)
 folded=synthesize(h,c,ph);short=synthesize(h[h<=255],c[h<=255],ph)
 ideal=synthesize(h[h*b<N/2],c[h*b<N/2],ph)
 rows.append({'bin':b,'kind':'oracle_qualification','inband_orders':h[h*b<N/2].tolist(),'511_vs255_rms_dbfs':db(rms(folded-short)),'fold_prediction_vs_actual_float1x_rms_dbfs':db(rms(folded-direct)),'1x_vs_ideal_rms_dbfs':db(rms(direct-ideal))})
 for factor,support,cutoff in [(2,32,.46),(4,32,.46),(8,32,.46),(64,32,.46),(64,128,.49),(128,128,.49)]:
  y=np.empty_like(x);r.reference(x,knees,y,len(x),factor,support,cutoff)
  phase=2*np.pi*b*(np.arange(2*N,3*N)-support)/N
  target=synthesize(h[h*b<N/2],c[h*b<N/2],phase)
  seg=y[2*N:];spec=np.fft.rfft(seg)/N;desired=np.zeros(len(spec),bool);desired[(h[h*b<N/2]*b).astype(int)]=True
  undesired=np.sum(abs(spec[~desired])**2)*2
  rows.append({'bin':b,'factor':factor,'support':support,'cutoff':cutoff,'ideal_bandlimited_error_rms_dbfs':db(rms(seg-target)),'non_desired_bin_rms_dbfs':db(float(np.sqrt(undesired))),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'whole_output_sha256':hashlib.sha256(y.tobytes()).hexdigest()})
result={'worker_id':'082','question':'Independent actual-knee periodic Fourier reference vs resampled outputs','kind':'experiment','status':'measured_isolated_periodic_oracle','method':'Piecewise adaptive quadrature real-law coefficients through511, independent of FIR. Float qualification via actual compiled shared softClip<float>. Sine-series fold predicts unfiltered1x. Intentional ideal brickwall inband target; stationary final period secondary diagnostics only, analytical known support delay, no fitted alignment/gain. Existing003 resampling ABI is actual shared-Float nonlinear path.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'run':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'float_source':sha256(A/'float.cpp'),'float_binary':sha256(P/'float.dylib'),'reference_binary':sha256(rpath),'private_shared_api':sha256(P/'dsp-lab/src/dsp_lab/periodic_oracle.py')},'scalar_results':{'quadrature_max_estimated_error':float(max(err)),'float_law':floatqual,'rows':rows},'conclusion':'See retained errors: non-desired-bin metric deliberately excludes intended harmonics, while total ideal residual retains filter attenuation/phase. No full-plugin quality or CPU claim.','limits':['Native Apple ARM64 isolated constant-knee clipper only; no upstream compressor/control/automation/stereo/hardware/listening.','Finite511-harmonic tail check is convergence evidence, not formal uniform bound. Quadrature is real law; Float quantization retained separately.','Stationary last period excludes startup/tails and cannot replace full-record gates. Complete rendered records hashed only; no claim full-record reference oracle.','Existing reference FIR shares mechanism with old path; Fourier oracle is independent but only periodic.','New shared proposal is private, not integrated/published. No CPU timing.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results'],indent=2))
