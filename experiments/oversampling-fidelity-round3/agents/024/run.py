from pathlib import Path
import sys,json,re,shutil,hashlib,difflib
import numpy as np
from dsp_lab.provenance import sha256
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parent
TMP=Path('/private/tmp/fatstack-r3-024')
import importlib.util
spec=importlib.util.spec_from_file_location('staged_phase_residual_bound',TMP/'dsp-lab/src/dsp_lab/phase_residual_bound.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
difference_bound=module.difference_bound
SRC=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h')
h8=np.array([float.fromhex(s[:-1]) for s in re.findall(r'-?0x[\da-f.]+p[+-]\d+f',SRC.read_text())])
h2=h8[::4]*4;h4=h8[::2]*2
N=3072; t=np.arange(N);rng=np.random.default_rng(24024)
def controls(kbase, dynamic):
    k=np.full(N+130,kbase)
    if dynamic:k[800:1300]=.999;k[1300:1800]=.9;k[1800:]=.97
    return k
def high_knee(k,f,n):
    z=np.arange(n)/f-16
    return np.interp(z,np.arange(len(k)),k,left=k[0],right=k[-1])
def oracle(x,k,h,f):
    up=np.zeros(len(x)*f);up[::f]=x
    v=np.convolve(up,h*f);kh=high_knee(k,f,len(v));a=np.abs(v);w=1-kh
    clipped=np.where(a<=kh,a,kh+w*np.tanh(np.divide(a-kh,w,out=np.zeros_like(a),where=w>0)))
    y=np.convolve(np.copysign(clipped,v),h)[::f]
    return y,kh
profiles=[]
profiles.append(('quiet',.02*np.sin(t*.03),.9,False,1.))
profiles.append(('near_knee',.91*np.sin(t*.43),.9,False,1.))
profiles.append(('hot_two_tone',1.4*np.sin(t*1.7)+.5*np.cos(t*.13),.9,False,1.))
profiles.append(('onset_history',np.where((t>=512)&(t<578),1.6*np.cos(t*.79),0),.9,True,1.))
profiles.append(('color_gain',np.where(t<2300,.98*np.sin(t*.43),0),.98,True,32.))
profiles.append(('noise',rng.normal(0,.2,N),.95,True,2.))
profiles.append(('silence',np.zeros(N),.9,True,64.))
profiles.append(('gain_amplified_quiet',.02*np.sin(t*.03),.9,True,100000.))
records=[]; failures=[]; negatives=[]
with audio_workspace() as audio:
    for name,left,kbase,dynamic,gainmax in profiles:
      for channel,x in enumerate((left,left*.937+np.roll(left,3)*.071)):
        k=controls(kbase,dynamic); y2,k2=oracle(x,k,h2,2);y4,k4=oracle(x,k,h4,4)
        gain=np.full(len(y2),gainmax); gain[:32]=1
        # Certificate has no access to nonlinear oracle outputs.
        b,work=difference_bound(x,k2,k4,h2,h4,gain)
        err=np.abs(y2-y4)*gain; safe=b<=1e-4
        bad=np.flatnonzero(err>b+1e-12)
        if len(bad): failures.append({'profile':name,'channel':channel,'indices':bad.tolist(),'max_excess':float(np.max(err-b))})
        rec={'profile':name,'channel':channel,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'bound_peak':float(b.max()),'actual_peak':float(err.max()),'certified_samples':int(safe.sum()),'total_samples':len(b),'false_safe':int(np.sum(safe&(err>1e-4))),**work}
        records.append(rec)
        for kind in ('ignore_gain','truncate_history'):
          if kind=='ignore_gain': nb=b/gain
          else:
            nb=np.zeros_like(b)
            for start in range(0,N,64):
              xx=np.zeros_like(x);xx[start:start+64]=x[start:start+64]
              bb,_=difference_bound(xx,k2,k4,h2,h4,gain)
              nb[start:start+64]=bb[start:start+64]
          ix=np.flatnonzero((nb<=1e-4)&(err>1e-4))
          if len(ix): negatives.append({'negative_control':kind,'profile':name,'channel':channel,'false_safe_count':len(ix),'first_index':int(ix[0]),'first_error':float(err[ix[0]]),'first_bound':float(nb[ix[0]])})
        np.savez(audio/(name+str(channel)+'.npz'),input=x,bound=b,error=err,knee=k,gain=gain)
        dest=TMP/(name+str(channel)+'.npz');shutil.copy2(audio/(name+str(channel)+'.npz'),dest)
    dense={p.name:sha256(p) for p in TMP.glob('*.npz')}
# Analytic cost on common full stream, excluding ends; counts multiply contributions.
work={'certificate_products_per_base_frame':129+129+65,'fixed4_products_per_base_frame':129+129,'selected2_products_per_base_frame':65+65,'certificate_plus_selected2_products':129+129+65+130,'certificate_tanh_calls':0,'fixed4_clip_evaluations':4,'selected2_clip_evaluations':2,'notes':'nested even phases share the 4x interpolation envelope; one residual decimation envelope plus one 65-tap linear-difference envelope; physical products not CPU timings; offline dense numpy does more zero-products'}
result={'worker_id':'024','question':'cheap prospective 2x-versus4x quality certificate from actual interpolation phase envelopes','kind':'certificate and cost falsification','status':'safe_in_declared_analytical_cohort_but_not_cheap','method':'PLAN.json frozen before probe; actual float32 taps promoted to float64; absolute interpolation envelope; cubic residual bound; full causal history and tails; no fitting/trimming','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/024/run.py'],'hashes':{'source':sha256(Path(__file__)),'shared_module':sha256(TMP/'dsp-lab/src/dsp_lab/phase_residual_bound.py'),'coefficients':sha256(SRC),'plan':sha256(ROOT/'PLAN.json'),'binary':None,'shared_provenance_module':sha256(Path(sys.modules['dsp_lab.provenance'].__file__)),'shared_package_version':getattr(sys.modules['dsp_lab'],'__version__','metadata unavailable; module hash retained'),'dense_artifacts':dense},'metrics':{'records':len(records),'certificate_violations':sum(len(f['indices']) for f in failures),'false_safe_samples':sum(r['false_safe'] for r in records),'certified_samples':sum(r['certified_samples'] for r in records),'total_samples':sum(r['total_samples'] for r in records)},'records':records,'full_failures':failures,'negative_controls':negatives,'physical_work':work,'conclusion':'Conservative envelope is valid for tested real-arithmetic limiter model but computing it plus 2x requires more FIR coefficient products than fixed4x. Reject as a cheap controller. Reductions mainly certify linear quiet/tail samples, not useful hot-path savings. Both oracle renders are validation-only and excluded from detector work; no saved CPU claimed.','limitations':['Not a floating-point rounding theorem or actual CMSIS native output validation','Not complete compressor/plugin, no quality-over1x reference','No transition/state-handover qualification','No CPU timing, hearing, device or production claim','Finite deterministic diagnostic cohort cannot prove universal safety'],'runnable_artifact':str(ROOT/'run.py')}
(ROOT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'metrics':result['metrics'],'negative_controls':negatives,'physical_work':work},indent=2))
