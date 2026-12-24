from pathlib import Path
import sys,ctypes,subprocess,json,importlib.util,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-054');P.mkdir(exist_ok=True)
D=P/'dsp-lab';M=D/'src/dsp_lab';M.mkdir(parents=True,exist_ok=True)
# Reuse the already tested private052 generic periodic reference unchanged.
refsrc=R/'experiments/oversampling-near1x-round2/agents/052/run.py'
spec=importlib.util.spec_from_file_location('periodic_reference',Path('/private/tmp/fatstack-r2-052/dsp-lab/src/dsp_lab/periodic_reference.py'));ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
refcopy=M/'periodic_reference.py';refcopy.write_bytes(Path(spec.origin).read_bytes())
module='''import numpy as np
def periodic_linear_upsample(values,factor):
    """Finite real1D metadata, positive integer factor; last wraps to first.
    Returns owned Float32 lengthN*factor. Offline periodic boundary, no state,
    allocations allowed; interpolation uses Float64 coordinates then Float32 cast.
    Not a causal product adapter or a bandlimited interpolation claim.
    """
    a=np.asarray(values,dtype=np.float32)
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all() or factor<1 or int(factor)!=factor: raise ValueError('finite nonempty1D and integer factor required')
    return np.interp(np.arange(len(a)*factor)/factor,np.arange(len(a)+1),np.r_[a,a[0]]).astype(np.float32)
'''
(M/'periodic_metadata.py').write_text(module)
s=importlib.util.spec_from_file_location('periodic_metadata',M/'periodic_metadata.py');meta=importlib.util.module_from_spec(s);s.loader.exec_module(meta)
contracts=0
for f in [1,2,4,8]:
 a=np.array([0,1,-1,0],dtype=np.float32);b=meta.periodic_linear_upsample(a,f);assert np.array_equal(b[::f],a);assert np.array_equal(meta.periodic_linear_upsample(np.ones(4,dtype=np.float32),f),np.ones(4*f,dtype=np.float32));contracts+=2
for a,f in [(np.array([]),2),(np.array([np.nan]),2),(np.array([1]),0),(np.array([1]),1.5)]:
 try:meta.periodic_linear_upsample(a,f);raise AssertionError('accepted invalid')
 except ValueError:contracts+=1
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(R/'plugins/Fatstack/src'),'-I'+str(get_include()),'-shared','-dynamiclib',str(A/'curve.cpp'),'-o',str(P/'curve.dylib')];subprocess.run(cmd,check=True,capture_output=True)
l=ctypes.CDLL(str(P/'curve.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');l.envelope.argtypes=[fp,fp,ctypes.c_int,ctypes.c_int];l.gain.argtypes=[fp,fp,fp,ctypes.c_int,ctypes.c_float];l.multiply.argtypes=[fp,fp,fp,ctypes.c_int]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
N=8192;FS=48000;rows=[];raw={};cases=[('single_hf',[(2560,.95)],0.,.5),('two_tone',[(1536,.65),(2560,.65)],0.,.5),('biased_lf',[(170,.8)],.3,.7)]
score=lambda a,b:study.score(np.column_stack([a,a]).astype(np.float32),np.column_stack([b,b]).astype(np.float32),FS)
for name,terms,dc,th in cases:
 def audio(f):
  t=signals.time_axis(FS*f,N*f);return np.ascontiguousarray(dc+sum(signals.tone(t,FS*bin/N,amp) for bin,amp in terms),dtype=np.float32)
 x=audio(1);e=np.empty_like(x);l.envelope(x,e,N,8);g=np.empty_like(x);l.gain(np.ones(N,dtype=np.float32),e,g,N,th);outputs={};curve_targets={}
 for f in [1,2,4,8,64,128]:
  xh=audio(f);gh=meta.periodic_linear_upsample(g,f);yh=np.empty_like(xh);l.multiply(xh,gh,yh,len(xh));outputs[f]=yh.astype(np.float64) if f==1 else ref.periodic_lowpass_decimate(yh,f)
  eh=meta.periodic_linear_upsample(e,f);ycurve=np.empty_like(xh);l.gain(xh,eh,ycurve,len(xh),th);curve_targets[f]=ycurve.astype(np.float64) if f==1 else ref.periodic_lowpass_decimate(ycurve,f)
  raw[name+'_'+str(f)]=outputs[f]
 # Base multiplication is exact to original once-per-base gain formula.
 assert np.array_equal(outputs[1].astype(np.float32).view(np.uint32),curve_targets[1].astype(np.float32).view(np.uint32))
 scores={str(f):score(outputs[128],outputs[f]) for f in [1,2,4,8,64]}
 rows.append({'name':name,'frequencies_hz':[FS*b/N for b,a in terms],'threshold':th,'base_curve_calls':N,'base_detector_updates_after_warmup':N,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'envelope_sha256':hashlib.sha256(e.tobytes()).hexdigest(),'gain_sha256':hashlib.sha256(g.tobytes()).hexdigest(),'base_exact_to_original':True,'vs_declared_interpolated_gain128':scores,'gain_over_1x_rms_db':{str(f):scores['1']['residual_rms_dbfs']-scores[str(f)]['residual_rms_dbfs'] for f in [2,4,8]},'new2_vs_original1_preservation':score(outputs[1],outputs[2]),'declared_gain128_vs052_envelope128':score(curve_targets[128],outputs[128]),'new2_vs052_envelope128':score(curve_targets[128],outputs[2])})
 raw[name+'_envelope']=e;raw[name+'_gain']=g
np.savez(P/'raw.npz',**raw)
api='periodic_metadata.periodic_linear_upsample(values,factor): finite nonempty real1D metadata, positive integer factor; periodic wrap last to first; returns owned Float32 N*factor, Float64 coordinate interpolation thenFloat32cast. Allocating offline mechanism, no state/causal/productlatency promise.12 constant/grid/invalid contracts pass. Existing052 Fourier API reused byte-for-byte; consumer owns once-per-base compressor gain composition and diagnostics.\n'
(D/'API.md').write_text(api);(A/'API.md').write_text(api)
patch='--- /dev/null\n+++ b/src/dsp_lab/periodic_metadata.py\n@@ -0,0 +1,'+str(len(module.splitlines()))+' @@\n'+''.join('+'+z+'\n' for z in module.splitlines());(A/'dsp-lab.patch').write_text(patch)
result={'worker_id':'054','question':'Interpolate base-rate compressor gain at high rate, preserving detector and curve clocks','kind':'experiment','status':'isolated_periodic_experiment_complete','method':'NativeAppleARM64 strictFP real fatstackDynamics envelope/reduction once per base sample; Float gain metadata linearly interpolated for native Float high-rate multiplication then private DSP Lab ideal periodic Fourier lowpass. Declared changed target versus052 interpolate-envelope-then-evaluate curve. Complete8192sample periodic diagnostics, no fitted gain/delay.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'plan':sha256(A/'PLAN.md'),'recipe':sha256(A/'run.py'),'native_source':sha256(A/'curve.cpp'),'binary':sha256(P/'curve.dylib'),'raw_local':sha256(P/'raw.npz'),'metadata_api':sha256(M/'periodic_metadata.py'),'periodic_reference':sha256(refcopy),'shared_dynamics':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'patch':sha256(A/'dsp-lab.patch')},'scalar_results':rows,'contracts':contracts,'candidate_path':str(P/'curve.dylib'),'conclusion':'Gain-sequence interpolation preserves base detector/curve update counts but intentionally changes high-rate gain law versus052. It can approach its own declared interpolated-gain reference; that is not restoration of a continuous-time compressor or proof of alias-only reduction. No promotion or CPU inference.','limits':['Isolated stationary periodic gain stage, duplicated mono scoring; not SDK/core/stereo linking/startup/events/tails/32frame causal implementation. Eight warm periods explicitly precede returned record.','Existing base envelope and gain aliases remain frozen in metadata. Linear interpolation adds its own response and differs from evaluating nonlinear gain curve between base samples.','64/128 ideal periodic reference convergence is self-consistency of declared interpolation target, not independent continuous-time compressor fidelity. All disagreements with052 target retained.','No selective controller or whole-plugin cost measurements; no CPU clocks/hardware/listening.','No production source, SDK, pin, shared checkout or default changed. Private generic API needs broader package/upstream qualification.']}
# Frozen synthetic metadata stress: target difference, not an actual envelope claim.
ees=np.tile(np.array([.1,2.],dtype=np.float32),N//2);gs=np.empty(N,dtype=np.float32);l.gain(np.ones(N,dtype=np.float32),ees,gs,N,.5)
eesh=meta.periodic_linear_upsample(ees,8);gsh=meta.periodic_linear_upsample(gs,8);other=np.empty(N*8,dtype=np.float32);l.gain(np.ones(N*8,dtype=np.float32),eesh,other,N*8,.5)
result['metadata_boundary_witness']={'kind':'synthetic metadata not asserted reachable from real detector','envelope_levels':[.1,2.],'threshold':.5,'factor':8,'comparison':score(other,gsh),'input_sha256':hashlib.sha256(ees.tobytes()).hexdigest(),'max_gain_difference':float(np.max(np.abs(gsh-other)))}
test=(A/'dsp-lab-tests.py').read_text();(D/'tests_periodic_metadata.py').write_text(test);subprocess.run([sys.executable,str(D/'tests_periodic_metadata.py')],check=True)
patch=(A/'dsp-lab.patch').read_text()+'--- /dev/null\n+++ b/tests/test_periodic_metadata.py\n@@ -0,0 +1,'+str(len(test.splitlines()))+' @@\n'+''.join('+'+z+'\n' for z in test.splitlines());(A/'dsp-lab.patch').write_text(patch)
result['hashes'].update(plan=sha256(A/'PLAN.md'),recipe=sha256(A/'run.py'),patch=sha256(A/'dsp-lab.patch'),shared_test=sha256(D/'tests_periodic_metadata.py'))
result['execution_failures']=['Initial recipe invocation had a1second shell timeout before any result; rerun with30second timeout completed. No timed partial output used.']
write_json(A/'result.json',result)
print(json.dumps([{'name':r['name'],'improvement2':r['gain_over_1x_rms_db']['2'],'convergence':r['vs_declared_interpolated_gain128']['64']['residual_rms_dbfs'],'preservation2':r['new2_vs_original1_preservation']['screen_pass'],'target_disagreement':r['declared_gain128_vs052_envelope128']['residual_rms_dbfs']} for r in rows],indent=2))
