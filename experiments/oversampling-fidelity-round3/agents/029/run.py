from pathlib import Path
import numpy as np,re,json,hashlib,sys,importlib.util,difflib
from dsp_lab.provenance import sha256
from dsp_lab.workspace import audio_workspace
R=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r3-029');M=T/'dsp-lab/src/dsp_lab/joint_window_bound.py'
s=importlib.util.spec_from_file_location('joint',M);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
C=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h');H=Path('/private/tmp/fatstack-r3-guardband/src/LimiterIsland.h')
h8=np.array([float.fromhex(x[:-1]) for x in re.findall(r'-?0x[\da-f.]+p[+-]\d+f',C.read_text())]);hs={2:h8[::4]*4,4:h8[::2]*2}
gs={f:np.convolve(h*f,h)[::f] for f,h in hs.items()};delta=gs[2]-gs[4]
phases=sum([m.constants(h,f) for f,h in hs.items()],[]);dl=sum(abs(h).sum() for h in hs.values())
N=1536;t=np.arange(N);rng=np.random.default_rng(2903)
profiles=[('constant_low_bandwidth',np.full(N,.8)),('constant_nonlinear',np.full(N,1.2)),('quiet_low',.02*np.sin(.03*t)),('near_knee',.92*np.sin(.22*t)),('hot_generated_harmonics',1.4*np.sin(.3*t)),('HF_quiet',.03*np.sin(2.7*t)),('onset',np.where((t>=512)&(t<544),1.7,0)),('noise',rng.normal(0,.3,N))]
rows=[];fails=[];neg=[];ih=hashlib.sha256();scans=0;bounds=0
with audio_workspace() as ws:
 for name,z in profiles:
  for ch,x0 in enumerate((z,z*.937+np.roll(z,3)*.071)):
   x=np.pad(x0,(0,96));k=np.full(len(x),.9);k[700:900]=.999;k[900:]=.94;gain=np.ones(len(x));gain[1000:]=4
   ih.update(x.tobytes());ih.update(k.tobytes());ih.update(gain.tobytes());ys={}
   for f,h in hs.items():
    up=np.zeros(len(x)*f);up[::f]=x;u=np.convolve(up,h*f)
    kh=np.interp(np.arange(len(u))/f-16,np.arange(len(k)),k,left=k[0],right=k[-1]);a=abs(u);w=1-kh
    v=np.copysign(np.where(a<=kh,a,kh+w*np.tanh((a-kh)/w)),u);ys[f]=np.convolve(v,h)[::f]
   err=abs(ys[2]-ys[4]);gg=np.pad(gain,(0,len(err)-len(gain)),mode='edge');err*=gg
   xp=np.pad(x,(80,len(err)-len(x)));kp=np.pad(k,(80,len(err)-len(k)),mode='edge');bs=[];old=joint=0;maxratio=0
   for start in range(0,len(err),16):
    end=min(start+16,len(err));window=xp[start:start+80+end-start];km=float(min(kp[start:start+80+end-start]));gm=float(max(gg[start:end]));b,e,p=m.bound(window,km,gm,phases,delta,dl);scans+=len(window);bounds+=1
    observed=float(max(err[start:end]));safe=b<=1e-4;old+=p<km*.98;joint+=e<km*.98;bs.extend([b]*(end-start))
    if observed>b+1e-11:fails.append(dict(profile=name,channel=ch,start=start,bound=b,error=observed))
    # Deliberately broken rules, tested against exact output comparison.
    for label,allow in [('HF_only',float(max(abs(np.diff(window))))<.05),('Color_only',km>=.94),('no_history',max(abs(xp[start+80:start+80+end-start]))<.05)]:
     if allow and observed>1e-4:neg.append(dict(rule=label,profile=name,channel=ch,start=start,error=observed))
   rows.append(dict(profile=name,channel=ch,certified_samples=int(np.sum(np.array(bs)<=1e-4)),samples=len(err),old_linear_blocks=old,joint_linear_blocks=joint,peak_error=float(max(err)),peak_bound=max(bs)))
   np.savez(ws/f'{name}{ch}.npz',input=x,error=err,bound=bs)
  # Dense output kept disposable, input recipe/hash and scalar witnesses retained.
shared=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src/dsp_lab')
patch=''.join(''.join(difflib.unified_diff([], p.read_text().splitlines(True), fromfile='/dev/null',tofile='b/'+str(p.relative_to(T/'dsp-lab')))) for p in [M,T/'dsp-lab/docs/JOINT_WINDOW_BOUND.md']);(R/'dsp-lab.patch').write_text(patch)
result=dict(worker_id='029',question='Joint level and finite-window bandwidth certificate versus peak-only current guardband policy',kind='actual-coefficient bounded stream certificate and negative controls',status='bounded_certificate_tested_no_performance_claim',method='Frozen plan; current actual guardband support/history and coefficient values, Float64 offline arithmetic; output-independent bound then offline independent 2x/4x limiter outputs. All samples startup/events/tails; no fitted alignment.',commands=['PYTHONPATH="/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src" /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/029/run.py'],hashes=dict(source=sha256(Path(__file__)),shared_module=sha256(M),coefficients=sha256(C),actual_controller=sha256(H),frozen=sha256(R/'FROZEN.md'),input=ih.hexdigest(),binary=None,shared_dependency={str(shared/p):sha256(shared/p) for p in ['provenance.py','workspace.py']}),metrics=dict(records=len(rows),certificate_violations=len(fails),certified_samples=sum(r['certified_samples'] for r in rows),total_samples=sum(r['samples'] for r in rows),old_linear_blocks=sum(r['old_linear_blocks'] for r in rows),joint_linear_blocks=sum(r['joint_linear_blocks'] for r in rows),negative_control_failures=len(neg)),physical_work=dict(block_bounds=bounds,window_elements_scanned=scans,minimum_input_passes=3,adjacent_subtractions=scans-bounds,phase_bound_pairs_per_block=len(phases),linear_delta_length=len(delta),runtime_convolutions=0,rendered_high_paths_in_detector=0,history_capacity_frames=128,read_history_frames=80,chunk_frames=16,notes='Python bound recomputes delta sums each block (2*65 coefficient visits); hoisting is possible but unimplemented. Includes repeated scans, control min/gain max, both bounds, and per-phase min/max arithmetic; no CPU conversion or saving claim.'),records=rows,full_failures=fails,negative_controls=neg,conclusion='Joint finite-window bound can certify near-constant high-level linear regions missed by peak-only bound; rejects nonlinear-generated-harmonic and onset blocks conservatively. Physical scan cost is substantial and cannot establish near1x CPU. No selected-path rendering is part of the detector.',limitations=['Bounded actual-coefficient stream, not actual compiled plugin output or production controller change.','Float64 real-arithmetic model; no Float32/FMA rounding proof.','No state handover/hold-time/legacy dispatch qualification.','No upstream compressor quality-over1x comparison or independent converged reference.','Slew term collapses to finite-window variation for this conservative worst-distance bound; no standalone spectral bandwidth estimate.','No timing, saved CPU, listening, hardware or readiness claim.'],runnable_artifact=str(R/'run.py'),private_staged_api=str(M))
(R/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['metrics']))
