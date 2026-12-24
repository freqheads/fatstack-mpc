from pathlib import Path
import sys,json,ctypes,subprocess,hashlib
import numpy as np
from scipy.signal import upfirdn
import dsp_lab
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r3-066');S=Path('/private/tmp/fatstack-r3-balanced')
dsp_lab.__path__.insert(0,str(P/'dsp-lab/src/dsp_lab'))
from dsp_lab.periodic_oracle import odd_sine_coefficients,synthesize
cmd=['clang++','-std=c++17','-O2','-fno-fast-math','-ffp-contract=on','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(S/'dsp-lab/src/dsp_lab/include'),'-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
f=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');f.taps.argtypes=[ctypes.c_int,dp];f.clip.argtypes=[fp,ctypes.c_int,ctypes.c_float]
N=2048;n=np.arange(N);rows=[];fail=[];raw={};qerr=[]
for factor in [2,4,8]:
 buf=np.empty(1025);nt=f.taps(factor,buf);h=buf[:nt].copy();up=(h*factor).astype(np.float32).astype(float)
 for b in [113,821,941]:
  omega=2*np.pi*b/(N*factor);Hu=np.sum(up*np.exp(-1j*omega*np.arange(nt)))/factor
  linearH=Hu*np.sum(h*np.exp(-1j*omega*np.arange(nt)));linearerr=abs(linearH-np.exp(-2j*np.pi*b*32/N))
  for amp,knee in [(.1,.95),(1.7,.99)]:
   k=float(np.float32(knee));a=amp*abs(Hu);cross=np.arcsin(min(k/a,1))
   def law(t):
    v=a*np.sin(t);return v if abs(v)<k else np.copysign(k+(1-k)*np.tanh((abs(v)-k)/(1-k)),v)
   orders,c,e=odd_sine_coefficients(law,511,breakpoints=([cross,np.pi-cross] if a>k else []));qerr.append(float(max(e)))
   desired=np.zeros(N);alias=np.zeros(N);short=np.zeros(N)
   for order,coef in zip(orders,c):
    Hd=np.sum(h*np.exp(-1j*omega*order*np.arange(nt)));term=coef*abs(Hd)*np.sin(order*(2*np.pi*b*n/N+np.angle(Hu))+np.angle(Hd))
    if order*b<N/2:desired+=term
    else:alias+=term
    if order<=255:short+=term
   model=desired+alias
   x=amp*np.sin(2*np.pi*b*np.arange(4*N)/N);hi=upfirdn(up,x,up=factor).astype(np.float32);f.clip(hi,len(hi),k);y=upfirdn(h,hi,down=factor)[3*N:4*N]
   # Ideal law coefficients refer to original input amplitude, independent of up-filter attenuation.
   def ideal_law(t):
    v=amp*np.sin(t);return v if abs(v)<k else np.copysign(k+(1-k)*np.tanh((abs(v)-k)/(1-k)),v)
   cr=np.arcsin(min(k/amp,1));ho,co,ee=odd_sine_coefficients(ideal_law,511,breakpoints=([cr,np.pi-cr] if amp>k else []))
   keep=ho*b<N/2;ideal=synthesize(ho[keep],co[keep],2*np.pi*b*(n-32)/N)
   direct=amp*np.sin(2*np.pi*b*(n-32)/N);v=direct.astype(np.float32);f.clip(v,len(v),k)
   row={'factor':factor,'bin':b,'amplitude':amp,'knee':k,'frequency_48000_hz':48000*b/N,'frequency_44100_hz':44100*b/N,'desired_orders':orders[orders*b<N/2].tolist(),'linear_gain_db':20*np.log10(abs(linearH)),'linear_phase_error_rad':float(np.angle(linearH*np.exp(2j*np.pi*b*32/N))),'linear_complex_error':float(linearerr),'folded_alias_rms_dbfs':db(rms(alias)),'desired_harmonics_error_dbfs':db(rms(desired-ideal)),'pipeline_model_residual_dbfs':db(rms(y-model)),'harmonic511_vs255_dbfs':db(rms(model-short)),'pipeline_ideal_error_dbfs':db(rms(y-ideal)),'one_ideal_error_dbfs':db(rms(v-ideal)),'improvement_over1x_db':db(rms(v-ideal))-db(rms(y-ideal)),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest()}
   rows.append(row)
   for key,limit in [('pipeline_model_residual_dbfs',-90),('harmonic511_vs255_dbfs',-100)]:
    if row[key]>limit:fail.append({'factor':factor,'bin':b,'amplitude':amp,'gate':key,'value':row[key],'limit':limit})
   if row['improvement_over1x_db']<0:fail.append({'factor':factor,'bin':b,'amplitude':amp,'gate':'quality_over1x_adverse_diagnostic','value_db':row['improvement_over1x_db']})
   raw[f'{factor}_{b}_{amp}']=np.array([y,model,desired,alias,ideal])
np.savez(P/'records.npz',**raw)
paths=[A/'run.py',A/'PLAN.json',A/'probe.cpp',P/'probe.dylib',P/'records.npz',P/'dsp-lab/src/dsp_lab/periodic_oracle.py',S/'src/GuardbandCoefficients.h',S/'src/LimiterIsland.h',S/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp']
result={'worker_id':'066','question':'Independent coherent harmonic fold qualification of current guardband stationary shifted tanh','kind':'new_case_numeric_falsification','status':'completed_with_retained_failures','method':'Reused R2-082 quadrature API in private stage, NEW frozen bins/amplitudes/knees and current008 coefficients/current BALANCED Hermite block. Independent ideal sine coefficients and analytic complex FIR transfer; explicit desired versus folded harmonic terms. Last stationary period, declared32 frame analytic phase, no fitted alignment. Not a new algorithm.','commands':[cmd,'OPENBLAS_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{str(p):sha256(p)for p in paths},'scalar_metrics':{'rows':len(rows),'quadrature_max_estimated_error':max(qerr),'cases':rows},'full_failures':fail,'conclusion':'See retained failures: independent model separates desired harmonic/passband error from aliases. Pure-sine interpolation model is a falsifiable approximation and residual includes interpolation images plus arithmetic differences; self-convergence alone cannot certify fidelity.','limitations':['Stationary monaural clipper only, no startup/tail/stereo/upstream compressor/adaptive transition or complete-source3 qualification.','Actual Float Hermite law and quantized coefficients, but convolution is Float64 scipy, not CMSIS runtime arithmetic.','Finite511 tail comparison and quadrature estimates are not rigorous interval bound.','20/48 normalized guardband means18375Hz at44.1k; no absolute20k fidelity or44.1 partition repair. Rates are re-labelings of same normalized stationary cases, not independent renders.','No CPU timing, hearing threshold, hardware, install, production or pin changes.','-90/-100dB checks are frozen analytic-model diagnostics, not approved product/audibility thresholds.'],'artifact':str(A/'run.py'),'records':str(P/'records.npz')}
write_json(A/'result.json',result)
print(json.dumps({'cases':len(rows),'failures':len(fail),'max_model_dbfs':max(r['pipeline_model_residual_dbfs']for r in rows),'worst_improvement_db':min(r['improvement_over1x_db']for r in rows),'max_linear_gain_db':max(abs(r['linear_gain_db'])for r in rows)}))
