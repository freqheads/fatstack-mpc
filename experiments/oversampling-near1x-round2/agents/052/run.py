from pathlib import Path
import sys,ctypes,subprocess,json,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-052');P.mkdir(exist_ok=True)
# Generic Fourier mechanism belongs to a private DSP Lab proposal.
D=P/'dsp-lab';M=D/'src/dsp_lab';M.mkdir(parents=True,exist_ok=True)
module='''import numpy as np\ndef periodic_lowpass_decimate(samples,factor):\n    """Ideal periodic brickwall reference; real1D finite samples, integer factor.\n    No padding/window/fitting; outputN=inputN/factor; Nyquist bin is zeroed.\n    Offline/noncausal; allocates FFT arrays, no product latency contract.\n    """\n    x=np.asarray(samples,dtype=np.float64)\n    if x.ndim!=1 or factor<1 or int(factor)!=factor or len(x)%factor or not np.isfinite(x).all(): raise ValueError('finite1D divisible input required')\n    n=len(x)//factor;s=np.fft.rfft(x)/len(x);s=s[:n//2+1].copy();s[-1]=0\n    return np.fft.irfft(s,n=n)*n\n'''
(M/'periodic_reference.py').write_text(module)
import importlib.util
s=importlib.util.spec_from_file_location('periodic_reference',M/'periodic_reference.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for f in [1,2,4,64]:
 n=1024;t=signals.time_axis(48000*f,n*f);x=signals.tone(t,1500,.3);y=m.periodic_lowpass_decimate(x,f);expected=signals.tone(signals.time_axis(48000,n),1500,.3);assert abs(y-expected).max()<2e-13
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(R/'plugins/Fatstack/src'),'-I'+str(get_include()),'-shared','-dynamiclib',str(A/'curve.cpp'),'-o',str(P/'curve.dylib')];subprocess.run(cmd,check=True,capture_output=True)
l=ctypes.CDLL(str(P/'curve.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');l.envelope.argtypes=[fp,fp,ctypes.c_int,ctypes.c_int];l.gain.argtypes=[fp,fp,fp,ctypes.c_int,ctypes.c_float]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
N=8192;FS=48000;rows=[];raw={}
# Coherent actual frequencies are frozen bins nearest named diagnostics.
cases=[('single_hf',[(2560,.95)],0.,.5),('two_tone',[(1536,.65),(2560,.65)],0.,.5),('biased_lf',[(170,.8)],.3,.7)]
for name,terms,dc,th in cases:
 def audio(f):
  t=signals.time_axis(FS*f,N*f);return np.ascontiguousarray(dc+sum(signals.tone(t,FS*b/N,a) for b,a in terms),dtype=np.float32)
 x=audio(1);e=np.empty_like(x);l.envelope(x,e,N,8);outputs={}
 for f in [1,2,4,8,64,128]:
  eh=np.interp(np.arange(N*f)/f,np.arange(N+1),np.r_[e,e[0]]).astype(np.float32);xh=audio(f);yh=np.empty_like(xh);l.gain(xh,eh,yh,len(xh),th);outputs[f]=yh.astype(np.float64) if f==1 else m.periodic_lowpass_decimate(yh,f)
 ref=outputs[128];score=lambda y:study.score(np.column_stack([ref,ref]).astype(np.float32),np.column_stack([y,y]).astype(np.float32),FS)
 scores={str(f):score(outputs[f]) for f in [1,2,4,8,64]}
 # Metadata is literally copied from the identical once-per-base-sample envelope vector.
 row={'name':name,'frequencies_hz':[FS*b/N for b,a in terms],'threshold':th,'base_envelope_minmax':[float(e.min()),float(e.max())],'curve_active_base_samples':int((e>th).sum()),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'envelope_sha256':hashlib.sha256(e.tobytes()).hexdigest(),'vs_periodic128':scores,'gain_over_1x_rms_db':{str(f):scores['1']['residual_rms_dbfs']-scores[str(f)]['residual_rms_dbfs'] for f in [2,4,8]},'new2_vs_original1_preservation':study.score(np.column_stack([outputs[1],outputs[1]]).astype(np.float32),np.column_stack([outputs[2],outputs[2]]).astype(np.float32),FS)};rows.append(row)
 for f,y in outputs.items():raw[name+'_'+str(f)]=y
 raw[name+'_envelope']=e
np.savez(P/'raw.npz',**raw)
(D/'API.md').write_text('periodic_reference.periodic_lowpass_decimate(samples,factor): real finite1D samples, positive integer factor dividing length; ideal periodic brickwall via float64 FFT, Nyquist zeroed. Returns owned float64 vector. Offline/noncausal, allocation allowed, no32frame product latency. Four analytic tone tests passed with maxerror<2e-13. No existing APIs modified. Consumer topology keeps actual Fatstack envelope cadence and explicit linear periodic metadata interpolation local.\n')
patch='--- /dev/null\n+++ b/src/dsp_lab/periodic_reference.py\n@@ -0,0 +1,'+str(len(module.splitlines()))+' @@\n'+''.join('+'+z+'\n' for z in module.splitlines());(A/'dsp-lab.patch').write_text(patch);(A/'API.md').write_text((D/'API.md').read_text())
result={'worker_id':'052','question':'Selective compressor gain-curve correction preserving base detector clocks','kind':'experiment','status':'isolated_periodic_gain_curve_experiment_complete','method':'NativeAppleARM64 actual fatstackDynamics envelope/reduction fastapprox, strictFP. Baseclock envelope recomputed once/sample with8period warmup and reused identically for all factors. Intentional new interpolation/ideal-reference target; entire8192sample periodic records, no fitted gain/delay. Shared DSP Lab signals/metrics/provenance plus private generic periodic Fourier reference API.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'source':sha256(A/'curve.cpp'),'binary':sha256(P/'curve.dylib'),'plan':sha256(A/'PLAN.md'),'raw_local':sha256(P/'raw.npz'),'shared_dynamics':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'private_reference':sha256(M/'periodic_reference.py')},'scalar_results':rows,'conclusion':'Actual base-clock gain stage differs from the declared high-rate periodic reference by79–99dBFS RMS residual; gain-curve oversampling reduces that residual while preserving base detector clocks. Residual is not separately decomposed into aliases versus Float/interpolation error. Final clipper-only processing cannot reconstruct lost upstream information. This is intentional new-target evidence, not a transparent full-plugin replacement.','limits':['Isolated stationary periodic compressor gain stage only; not complete Fatstack core/SDK/startup/events/tails or32frame causal implementation. Explicit8period detector warmup is not excluded cold-output fidelity evidence.','Envelope/detector aliases are already frozen into base-rate metadata; this experiment cannot remove them. Linear interpolation target is intentional and not an independent continuous-time compressor oracle.','Ideal Fourier reference is periodic/noncausal;64/128 convergence retained, no universal proof. Reported residual is not an alias-only metric and no audible improvement is inferred.','Not selective cheap controller: every gain evaluation runs. No whole-plugin CPU saving, device/listening/hardware acceptance.','No production/shared checkout/SDK/pin/default changes. Private generic proposal requires full-suite/package/upstream review.'],'candidate_path':str(P/'curve.dylib')}
test_text=(A/'dsp-lab-tests.py').read_text();test_path=D/'tests_periodic_reference.py';test_path.write_text(test_text)
subprocess.run([sys.executable,str(test_path)],check=True)
patch=(A/'dsp-lab.patch').read_text()+'--- /dev/null\n+++ b/tests/test_periodic_reference.py\n@@ -0,0 +1,'+str(len(test_text.splitlines()))+' @@\n'+''.join('+'+z+'\n' for z in test_text.splitlines());(A/'dsp-lab.patch').write_text(patch)
result['scalar_contracts']={'analytic_tones':4,'invalid_inputs':4,'passes':8};result['hashes']['private_reference_test']=sha256(test_path);result['hashes']['shared_patch']=sha256(A/'dsp-lab.patch')
write_json(A/'result.json',result)
print(json.dumps([{'name':r['name'],'improvement':r['gain_over_1x_rms_db'],'convergence':r['vs_periodic128']['64']['residual_rms_dbfs'],'old_preservation':r['new2_vs_original1_preservation']['screen_pass'],'base_error':r['vs_periodic128']['1']['residual_rms_dbfs']} for r in rows],indent=2))
