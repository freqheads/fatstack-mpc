from pathlib import Path
import sys,json,ctypes,subprocess,difflib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
HERE=Path(__file__).resolve().parent; OUT=Path('/private/tmp/fatstack-r2-057'); SH=OUT/'dsp-lab'; BASE=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
# Shared proposal is copied from this retained reconstructing recipe.
module='''"""Experimental finite-support steady-period error certificate (float64 FIR model)."""
import numpy as np
def steady_period(taps, period):
    """Newest-first FIR output for indefinitely repeated finite period; no state mutation."""
    taps=np.asarray(taps,dtype=float); p=np.asarray(period,dtype=float)
    if not len(p) or not np.all(np.isfinite(taps)) or not np.all(np.isfinite(p)): raise ValueError('finite nonempty period required')
    return np.array([sum(h*p[(phase-k)%len(p)] for k,h in enumerate(taps)) for phase in range(len(p))])
def deviation_bound(up_phase_l1, down_l1, input_radius, nonlinear_lipschitz=1.):
    """Real-arithmetic absolute bound; requires FULL composed FIR support and stationary controls. No Float rounding allowance supplied."""
    if min(up_phase_l1,down_l1,input_radius,nonlinear_lipschitz)<0: raise ValueError('negative bound')
    return up_phase_l1*down_l1*input_radius*nonlinear_lipschitz
'''
p=SH/'src/dsp_lab/near_constant.py';p.write_text(module)
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],module.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/near_constant.py')))
sys.path.insert(0,str(p.parent));from near_constant import steady_period,deviation_bound
cpp=OUT/'clip.cpp';cpp.write_text('#include <dsp_lab/runtime_dynamics.hpp>\nextern "C" float clip(float x,float k){return dsp_lab::runtime::softClip(x,k);}\n')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(BASE/'src/dsp_lab/include'),'-dynamiclib',str(cpp),'-o',str(OUT/'clip.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(OUT/'clip.dylib'));lib.clip.argtypes=[ctypes.c_float,ctypes.c_float];lib.clip.restype=ctypes.c_float
clip=np.vectorize(lib.clip,otypes=[float]);rows=[]; negatives=[];inputs=[]
for factor in (2,4,8):
 t=np.arange(32*factor+1,dtype=float); z=t-16*factor; cutoff=.46/factor
 taps=2*cutoff*np.sinc(2*cutoff*z)*(.42-.5*np.cos(2*np.pi*t/(len(t)-1))+.08*np.cos(4*np.pi*t/(len(t)-1)));taps/=sum(taps)
 # Match proposed Float coefficient quantization, but retain declared double accumulation model.
 up=(taps*factor).astype(np.float32).astype(float);down=taps.astype(np.float32).astype(float)
 phase=np.array([sum(up[j::factor]) for j in range(factor)]); ul1=max(sum(abs(up[j::factor])) for j in range(factor));dl1=sum(abs(down))
 for center in (.3,.9,1.1,2.):
  for radius in (0.,1e-7,1e-5,1e-3):
   x=center+radius*np.sin(np.arange(640)*2.713);x=x.astype(np.float32).astype(float);inputs.append(x.tobytes());knee=.9
   ins=np.zeros(len(x)*factor);ins[::factor]=x
   hi=np.convolve(ins,up)[:len(ins)];wet=clip(hi,knee);reference=np.convolve(wet,down)[:len(ins)][::factor]
   period=clip(center*phase,knee);constant=float(steady_period(down,period)[0]);candidate=np.full(len(x),constant)
   # Eligibility requires complete combined support of 64 base frames.
   eligible=np.array([n>=64 and max(abs(x[n-64:n+1]-center))<=radius+1e-7 for n in range(len(x))]);candidate[~eligible]=reference[~eligible]
   bound=deviation_bound(ul1,dl1,radius+1e-7)
   # Native Float nonlinear evaluation adds quantization; explicit experimental allowance, NOT rigorous libm bound.
   allowance=dl1*4*np.finfo(np.float32).eps
   err=abs(candidate-reference);assert max(err)<=bound+allowance
   rows.append(dict(factor=factor,center=center,radius=radius,eligible_frames=int(sum(eligible)),peak=float(max(err)),rms_db=float(db(rms(candidate-reference))),real_arithmetic_bound=bound,float_nonlinearity_allowance=allowance,exact=bool(np.array_equal(candidate,reference))))
  # Constant current input is insufficient if old FIR support differs.
  x=np.full(160,center);x[:60]=-center;ins=np.zeros(len(x)*factor);ins[::factor]=x
  y=np.convolve(clip(np.convolve(ins,up)[:len(ins)],.9),down)[:len(ins)][::factor]
  negatives.append(dict(kind='history_ignored',factor=factor,center=center,error_at_first_constant=float(abs(y[60]-constant))))
 # Constant input does not justify constant output when knee changes.
 x=np.full(160,1.1);ins=np.zeros(len(x)*factor);ins[::factor]=x;hi=np.convolve(ins,up)[:len(ins)]
 knees=np.where(np.arange(len(ins))<100*factor,.9,.1);y=np.convolve(clip(hi,knees),down)[:len(ins)][::factor]
 old=float(steady_period(down,clip(1.1*phase,.9))[0]);negatives.append(dict(kind='knee_change_ignored',factor=factor,error_peak=float(max(abs(y[100:]-old)))))
result=dict(worker_id='057',question='Near-constant limiter-input analytical FIR shortcut versus exact steady constant',kind='experiment',status='bounded_isolated_prototype_not_integrated',method='48 synthetic finite records; actual native Float softClip via shared C++ API; actual32-base Blackman FIR design/Float coefficients, double convolution model. Complete startup retained through exact fallback; no fitting. Phase-period steady output preserves phase DC ripple. Input radius covers full64-base composed support. Fixedknee only.',commands=[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(HERE/'run.py')]],hashes=dict(runner=sha256(__file__),shared_proposal=sha256(p),clip_source=sha256(cpp),binary=sha256(OUT/'clip.dylib'),actual_clip_header=sha256(BASE/'src/dsp_lab/include/dsp_lab/runtime_dynamics.hpp'),input_sha256=__import__('hashlib').sha256(b''.join(inputs)).hexdigest()),scalar_results=dict(cases=len(rows),bound_plus_explicit_allowance_passes=len(rows),largest_peak=max(r['peak'] for r in rows),negative_controls=negatives),cases=rows,conclusion='Near-constant input gives an approximation bounded by interpolation-phaseL1*decimatorL1*radius under fixedcontrols, plus separately qualified rounding. Unlike011 exact postclip plateau, nonzero radius generally changes samples and histories must remain truthful. Current-only constancy and ignoredknee automation are falsified. No CPU saving established.',limits=['Isolated model, notfullwrapper/nativeFloatFIR; no32-frame product latency acceptance ortransition/state integration.','Double FIR model; actual FloatMAC/CMSIS roundoff and rigorous libm error certificate remain unqualified. Explicit allowance empirical only.','No CPU timings, MPC, listening, quality-over1x orcomplete-consumer gates.','History must be advanced with actual inputs or retained/replayed; replacing state by center accumulates unqualified handovererror.'],runnable_candidate_path=str(p))
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
