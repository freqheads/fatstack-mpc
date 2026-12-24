from pathlib import Path
import math,json,sys
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4]; HERE=Path(__file__).parent
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
# Fatstack-specific coefficient/control design copied faithfully from Path::configure.
def design(f):
 h=[];N=32*f+1
 for k in range(N):
  t=k-(N-1)/2;c=.46/f
  h.append((2*c if t==0 else math.sin(2*math.pi*c*t)/(math.pi*t))*(.42-.5*math.cos(2*math.pi*k/(N-1))+.08*math.cos(4*math.pi*k/(N-1))))
 h=np.array(h)/sum(h);g=np.zeros(65)
 for n in range(65):
  for k in range(N):
   j=n*f-k
   if 0<=j<N:g[n]+=f*h[k]*h[j]
 return h,g
rows=[];certs=[]
for f in (2,4,8):
 h,g=design(f); gs=(g+g[::-1])/2;dc=float(sum(gs)-1)
 q=np.array([sum(gs[32+j]*(j-abs(l)) for j in range(abs(l)+1,33)) for l in range(-31,32)])
 r=gs.copy();r[32]-=sum(gs)
 recon=np.convolve(q,[1,-2,1]); algebra_error=float(max(abs(recon-r)))
 assert algebra_error<1e-14
 C=float(sum(abs(q))); asym=float(sum(abs(g-gs)))
 interp=max(sum(abs(f*h[p::f])) for p in range(f));down=float(sum(abs(h)))
 certs.append(dict(factor=f,dc_defect=dc,second_difference_l1=C,asymmetry_l1=asym,reconstruction_peak=algebra_error,interpolation_l1=interp,down_l1=down))
 n=8192;t=signals.time_axis(48000,n)
 cases={'smooth117Hz':signals.tone(t,117.13,.03),'low20Hz':signals.tone(t,20.17,.03),'HF23190Hz':signals.tone(t,23190,.03),'random':signals.normal_noise(.015,n,seed=16016),'impulse':np.r_[.03,np.zeros(n-1)],'dc_start_stop':np.full(n,.03)}
 for name,x0 in cases.items():
  x=np.r_[np.zeros(64),x0,np.zeros(64)];N=len(x)
  filtered=np.convolve(x,g)[:N];identity=np.r_[np.zeros(32),x[:-32]]
  # Local bound at every output; finite support, including startup and tails.
  d2=abs(np.diff(np.r_[0.,x,0.],n=2));local=np.zeros(N)
  peak=float(max(abs(x)))
  for out in range(N):
   center=out-32
   lo=max(0,center-31);hi=min(N,center+32)
   M=float(max(d2[lo:hi],default=0))
   local[out]=C*M+(abs(dc)+asym)*peak
  upsampled=np.zeros(N*f);upsampled[::f]=x
  interpolation=np.convolve(upsampled,h*f)[:N*f].astype(np.float32).astype(np.float64)
  assert max(abs(interpolation))<.9*.98
  actual=np.convolve(interpolation,h)[::f][:N].astype(np.float32).astype(np.float64)
  err=abs(filtered-identity)
  assert np.all(err <= local+1e-14),(f,name,max(err-local))
  # Float boundary in actual linear oversampling: round interpolation, FIR then round output.
  round_bound=(2**-24)*(interp*down+sum(abs(g))+1)*peak+1e-12*peak
  bound=local+round_bound
  actual_err=abs(actual-identity)
  assert np.all(actual_err<=bound+1e-14)
  certified=bound<=1e-4
  rows.append(dict(factor=f,probe=name,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),peak_error=float(max(err)),float_cascade_error_peak=float(max(actual_err)),float_cascade_bound_violations=int(sum(actual_err>bound+1e-14)),bound_peak=float(max(bound)),rounding_allowance=round_bound,identity_accepted_frames=int(sum(certified)),frames=N,accepted_error_peak=float(max(actual_err[certified],default=0)),metrics=study.score(signals.stereo(filtered,filtered),signals.stereo(identity,identity),48000)))
write_json(HERE/'result.json',dict(worker_id='016',question='Certified smooth-signal identity1x branch against ceiling filters',kind='experiment',status='implemented_and_tested',method='Exact finite-support centered second-difference decomposition of fused65 ceiling FIR; full-record cold-start/tail convolution tests. Identity retains32-frame delay. Mathematical bound includes DC defect and asymmetry; conservative Float-boundary allowance separately included. 1e-4 instantaneous absolute-error diagnostic budget, not hearing gate.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/016/run.py'],hashes={'source':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'script':sha256(Path(__file__))},certificates=certs,cases=rows,limits=['No plugin implementation, CPU timing, hardware or listening test.','Signal bound applies only with existing no-clipping interpolation certificate and unchanged aligned post gain; post-gain absolute bound must multiply by maximum gain.','Local second-difference window reaches current input and entire past64-frame support; cannot use only previously quiet blocks.','Mathematical proof is for coefficients reconstructed from source design; production compiler/CMSIS end-to-end validation remains needed.','Identity bypass preserves group delay but intentionally omits ceiling filtering only where bounded; cannot preserve filtering exactly for arbitrary inputs.','Finite tests validate bound algebra, not universal Float implementation proof.'],conclusions=['Blind linear-region1x bypass fails for high-frequency input despite no clipping.','Centered curvature plus DC defect gives a valid deterministic identity-error bound on all finite supported samples; no FFT or spectral-fit assumption.','Use the bound only for opt-in engineering budget exploration; total detector cost and abrupt decision/state continuity unmeasured.']))
print(json.dumps({'certificates':certs,'cases':[{k:r[k] for k in ('factor','probe','peak_error','bound_peak','identity_accepted_frames','frames')} for r in rows]},indent=2))
