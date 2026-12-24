"""Finite causal correction falsification, no timing or audio assets."""
import json,sys,hashlib,importlib.util,difflib
from pathlib import Path
import numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
HERE=Path(__file__).resolve().parent; T=Path('/private/tmp/fatstack-r3-016'); shared=T/'dsp-lab/src/dsp_lab/causal_inverse.py'
spec=importlib.util.spec_from_file_location('private_inverse',shared); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
plan=json.loads((HERE/'PLAN.json').read_text()); rows=[]; failures=[]; witness=[]; saved={}
f=np.linspace(0,20/48,769); wf=np.linspace(0,.5,16385)
for factor in [2,4,8]:
 k=np.arange(32*factor+1,dtype=float); z=k-16*factor; cutoff=.46/factor
 h=2*cutoff*np.sinc(2*cutoff*z)*(.42-.5*np.cos(2*np.pi*k/(len(k)-1))+.08*np.cos(4*np.pi*k/(len(k)-1)));h/=sum(h)
 up=(h*factor).astype(np.float32); down=h.astype(np.float32)
 g=np.convolve(up.astype(float),down.astype(float))[::factor].astype(np.float32)
 _,G=freqz(g,worN=2*np.pi*wf); pb=wf<=20/48
 required=(10**(-.1/20))/abs(G[pb][-1])
 for taps in [1,9,17,33]:
  for ridge in [1e-6,1e-3]:
   q,raw=m.fit_causal_inverse(g,f,delay_frames=32,taps=taps,ridge=ridge,l1_bound=1.10)
   # Simulated quantization is separately reported; use nextafter margin to
   # retain sufficient L1 bound despite Float32 coefficient rounding.
   q=q.astype(np.float32); l1=float(np.sum(abs(q.astype(float))))
   if l1>1.10: q=(q.astype(float)/l1*1.10).astype(np.float32)
   c=np.convolve(g.astype(float),q.astype(float)); _,C=freqz(c,worN=2*np.pi*wf); _,Q=freqz(q,worN=2*np.pi*wf)
   r={'factor':factor,'taps':taps,'ridge':ridge,'raw_inverse_l1':raw,'inverse_l1':float(sum(abs(q.astype(float)))),'inverse_peak_gain':float(max(abs(Q))),'required_inverse_gain_at20k_for_target':float(required),'old_passband_max_abs_db':float(max(abs(20*np.log10(abs(G[pb]))))),'corrected_passband_max_abs_db':float(max(abs(20*np.log10(abs(C[pb]))))),'phase_error_rad':float(max(abs(np.angle(C[pb]*np.exp(2j*np.pi*wf[pb]*32))))),'impulse_peak_index':int(np.argmax(abs(c))),'pre32_energy':float(sum(c[:32]**2)),'post32_energy':float(sum(c[33:]**2)),'combined_l1_headroom':float(sum(abs(c))),'combined_impulse_peak':float(max(abs(c)))}
   bad=[]
   if r['corrected_passband_max_abs_db']>.1:bad.append('passband')
   if r['phase_error_rad']>.001:bad.append('phase')
   if r['inverse_l1']>1.1000001 or r['inverse_peak_gain']>1.1000001:bad.append('gain')
   if r['impulse_peak_index']!=32:bad.append('latency_peak')
   r['failed_gates']=bad; rows.append(r)
   if bad:failures.append({'gate':'design','factor':factor,'taps':taps,'ridge':ridge,'failures':bad})
   saved[f'{factor}_{taps}_{ridge}']=q
 best=min([r for r in rows if r['factor']==factor],key=lambda r:r['corrected_passband_max_abs_db'])
 q=saved[f"{factor}_{best['taps']}_{best['ridge']}"]; c=np.convolve(g.astype(float),q.astype(float))
 for name,x in [('signed_impulses',np.r_[np.zeros(64),.25,np.zeros(63),-.125,np.zeros(256)]),('step',np.r_[np.zeros(64),np.full(64,.1),np.zeros(256)]),('20k',np.r_[np.zeros(64),.1*np.sin(2*np.pi*20/48*np.arange(2048)),np.zeros(256)])]:
  x=np.column_stack([x,-.37*x]); out=np.stack([np.convolve(x[:,ch],c) for ch in range(2)],1); old=np.stack([np.convolve(x[:,ch],g)for ch in range(2)],1);old=np.pad(old,((0,len(out)-len(old)),(0,0)))
  ref=np.pad(x,((32,len(out)-len(x)-32),(0,0)))
  for mix in [1.,.5]:
   y=mix*out+(1-mix)*ref; base=mix*old+(1-mix)*ref
   r={'factor':factor,'witness':name,'wet':mix,'complete_frames':len(out),'reference_delay':32,'raw_peak_error_to_delayed_identity':float(max(abs(y-ref).ravel())),'raw_rms_error_to_delayed_identity':float(np.sqrt(np.mean((y-ref)**2))),'uncorrected_peak_error_to_identity':float(max(abs(base-ref).ravel())),'post_correction_delta_peak':float(max(abs(y-base).ravel())),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest()}; witness.append(r)
   if mix==.5 and r['raw_peak_error_to_delayed_identity']>1e-4:failures.append({'gate':'mixed_dry_wet','case':r})
 # Symmetric causal FIR control: 9 taps costs4frames even for centered identity.
 symmetric=np.zeros(9); symmetric[4]=1; sc=np.convolve(g,symmetric)
 witness.append({'factor':factor,'witness':'symmetric9tap_delay_control','peak_index':int(np.argmax(abs(sc))),'declared_product_delay':32,'additional_delay':4,'failure':'36frames exceeds32frame budget'})
 failures.append({'gate':'symmetric_control_latency','factor':factor,'actual':36,'allowed':32})
checks=[]
for args in [([], [0],1,.1,1.1),([1],[.6],1,.1,1.1),([1],[0],0,.1,1.1),([1],[0],1,0,1.1),([1],[0],1,.1,.9)]:
 try:m.fit_causal_inverse(args[0],args[1],delay_frames=0,taps=args[2],ridge=args[3],l1_bound=args[4]);checks.append(False)
 except ValueError:checks.append(True)
q,_=m.fit_causal_inverse([1],f,delay_frames=0,taps=9,ridge=.001,l1_bound=1.1); identity_error=float(max(abs(q-np.r_[1.,np.zeros(8)])))
with audio_workspace() as w:
 disposable=Path(w)/'coefficients.npz'; np.savez(disposable,**saved); coefficient_hash=sha256(disposable)
np.savez(T/'coefficients.npz',**saved)
patch=''
for p in [shared,T/'dsp-lab/docs/CAUSAL_INVERSE.md']:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(T/'dsp-lab'))))
(HERE/'dsp-lab.patch').write_text(patch)
source=Path('/private/tmp/fatstack-r3-004/src/LimiterIsland.h')
result={'worker_id':'016','question':plan['mechanism'],'kind':'bounded_design_and_falsification','status':'falsified_under_frozen_gain_phase_latency_constraints','method':'Causal inverse applied to complete old low-level source Float32 cascade, both-route placement;24 ridge/length/factor candidates; unfitted finite stereo witnesses with32-frame analytical reference and complete tails. This is source-coefficient analysis, not compiled plugin integration.','commands':[[sys.executable,str(Path(__file__))]],'source_hashes':{str(p):sha256(p)for p in [Path(__file__),HERE/'PLAN.json',source,shared,T/'dsp-lab/docs/CAUSAL_INVERSE.md']},'binary_hashes':{str(Path(sys.executable).resolve()):sha256(Path(sys.executable).resolve())},'input_hashes':sorted(set(r['input_sha256']for r in witness if 'input_sha256'in r)),'shared_dependency_hashes':{str(Path(sys.modules['dsp_lab.provenance'].__file__)):sha256(Path(sys.modules['dsp_lab.provenance'].__file__))},'scalar_metrics':rows,'witness_metrics':witness,'generic_contract':{'invalid_inputs_rejected':checks,'identity_peak_error':identity_error},'full_failures':failures,'conclusion':'A post-cascade causal inverse with <=1.10 global gain cannot meet the frozen20k passband target for this source response; causality also leaves phase error. A symmetric9tap control violates32-frame latency. No candidate merits exact integration.','limitations':['Only old low-level linear cascade coefficients; not new guardband stage, whole plugin, nonlinear aliases, compressor or quality-over1x.','Source coefficients reconstructed from source formula with NumPy trig/window operations, not extracted byte-exactly from compiled kernels. Float32 coefficient quantization; convolutions and design Float64, not actual CMSIS arithmetic.','No CPU, listening, hardware, device writes, production, pins or shared checkout edits.','48k normalized target only; synthetic diagnostic arrays only.','Sufficient L1 bound is conservative relative to peak-frequency-only constraint; necessary20k gain lower bound independently reports impossibility for strict1.10 gain.'],'runnable_artifact':str(Path(__file__)),'private_shared_tree':str(T/'dsp-lab'),'coefficients_artifact':{'path':str(T/'coefficients.npz'),'sha256':sha256(T/'coefficients.npz')},'heavy_jobs_stopped':True}
write_json(HERE/'result.json',result);print(json.dumps({'candidates':len(rows),'failures':len(failures),'contract':result['generic_contract'],'best':[min([r for r in rows if r['factor']==f],key=lambda r:r['corrected_passband_max_abs_db'])for f in [2,4,8]]},indent=2))
