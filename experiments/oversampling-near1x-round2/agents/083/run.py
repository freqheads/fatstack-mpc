from pathlib import Path
import ctypes,sys,importlib.util,json
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-083')
spec=importlib.util.spec_from_file_location('retention',P/'dsp-lab/src/dsp_lab/spectral_retention.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
refpath=Path('/private/tmp/fatstack-r2-003/reference.dylib');ref=ctypes.CDLL(str(refpath));ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
p20=Path('/private/tmp/fatstack-r2-020/cascade.dylib');c20=ctypes.CDLL(str(p20));c20.cascade.argtypes=[f32,f32,ctypes.c_int,ctypes.c_float];c20.base.argtypes=c20.cascade.argtypes
p21=Path('/private/tmp/fatstack-r2-021/cascade.dylib');c21=ctypes.CDLL(str(p21));c21.cascade8.argtypes=c20.cascade.argtypes
N=4096;n=4*N;rate=48000;k=float(np.float32(.7));rows=[];raw={}
def law(x):
 a=abs(x);return np.where(a<k,x,np.sign(x)*(k+(1-k)*np.tanh((a-k)/(1-k))))
def reference(x,f,s,c):
 y=np.empty(len(x),np.float64);ref.reference(np.ascontiguousarray(x,dtype=np.float64),np.full(len(x),k,np.float32),y,len(x),f,s,c);return y
for name,bins,amps,desired,suspect in [('single_linear',[1707],[.001],[1707],[1025,343]),('single_clipped',[1707],[1.5],[1707],[1025,343]),('two_tone',[1447,1709],[.85,.85],[1447,1709,1185,1971],[245,1031,507,769])]:
 t=signals.time_axis(rate,n);x=sum(signals.tone(t,rate*b/N,a) for b,a in zip(bins,amps));x[:N]=0;x[-N:]=0;x=x.astype(np.float32)
 # Independent direct high-density nonlinear periodic quadrature, no FIR.
 coeffs={}
 for factor in (64,128):
  tt=signals.time_axis(rate*factor,N*factor);v=sum(signals.tone(tt,rate*b/N,a) for b,a in zip(bins,amps));coeffs[factor]=np.fft.rfft(law(v))/(N*factor)
 ideal=coeffs[128][desired];outputs={'current8':(reference(x,8,32,.46),32),'long128':(reference(x,128,128,.49),128)}
 for label,lib,fn in [('redesign020',c20,'cascade'),('redesign021',c21,'cascade8'),('base1',c20,'base')]:
  y=np.empty_like(x);getattr(lib,fn)(x,y,len(x),k);outputs[label]=(y,0 if label=='base1' else 32)
 out={}
 for label,(y,delay) in outputs.items():
  target=ideal*np.exp(-2j*np.pi*np.asarray(desired)*delay/N);q=m.retention(y[2*N:3*N],target,desired,suspect)
  q['desired_gain_db']=(20*np.log10(np.maximum(q['desired_magnitude_ratios'],1e-300))).tolist()
  q['whole_vs_current8']=study.score(np.column_stack([outputs['current8'][0]]*2).astype(np.float32),np.column_stack([y]*2).astype(np.float32),rate)
  q['whole_vs_long128_analytical_padding']=study.score(np.column_stack([np.pad(outputs['long128'][0],(0,128-delay))]*2).astype(np.float32),np.column_stack([np.pad(y,(128-delay,0))]*2).astype(np.float32),rate)
  out[label]=q;raw[name+'_'+label]=y
 rows.append({'name':name,'desired_bins':desired,'suspect_fold_bins':suspect,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'independent64_128_coefficient_max_error':float(np.max(abs(coeffs[64][desired]-ideal))),'outputs':out})
 raw[name+'_input']=x
np.savez(P/'records.npz',**raw)
write_json(A/'result.json',{'worker_id':'083','question':'Alias-fold/IMD metrics retain desired HF energy','kind':'experiment','status':'bounded_native_diagnostic_complete','method':'Actual003current32/.46+long128/.49 and020/021nativeclipper outputs; Float knee. Independent no-FIR64/128 direct-periodic quadrature. Secondary coherent4096frame steady segment [8192,12288); full16384frame burst records and old8/reference failures retained separately. Desired IMD3 bins included; suspectfoldbins explicitly disjoint, not all spectral distortion.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(P/'dsp-lab/tests/test_spectral_retention.py')],'hashes':{'script':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'current_and_reference_binary':sha256(refpath),'020binary':sha256(p20),'021binary':sha256(p21),'shared_proposal':sha256(P/'dsp-lab/src/dsp_lab/spectral_retention.py'),'records':sha256(P/'records.npz')},'scalar_results':rows,'scope':'isolated clipper, native AppleARM64; no fullwrapper/cpu/hardware/listening','limits':['Coherent stationary diagnostics cannot replace whole original records. No fitting or normalization. Declared delay compensation only.','Independent real-valued tanh ignores Float rounding;64/128 convergence bounds only chosen desired coefficients, not universal reference.','Suspect bins can contain higher-order inband contributions and are diagnostics, not certified pure aliases. No all-order separation.','003filter sharesDSP LabFIR and FloatsoftClip with consumer; upstream compressor aliases retained in086projection but absent here.','No accepted passband/audibility threshold; no promotion. Shared API proposal private/unpublished.'],'failures':['Old8preservation failures retained in each output. Lower suspect energy alone is invalid evidence when desired HF energy attenuates.'],'conclusion':'Inspect desired complex error and per-component gain jointly with suspectfoldpower; muting negative control lowers suspected distortion but fails desired retention. 086 mixed completeconsumer reference results remain unchanged.','candidate_path':str(P/'dsp-lab'),'raw_records':str(P/'records.npz')})
for row in rows:print(row['name'],{k:[round(vv,4) for vv in v['desired_gain_db']] for k,v in row['outputs'].items()})
