from pathlib import Path
import sys,json,importlib.util
import numpy as np
from dsp_lab import signals
from dsp_lab.waveform import compare
from dsp_lab.provenance import sha256
from dsp_lab.metrics import db,rms
HERE=Path(__file__).resolve().parent
P=Path('/private/tmp/fatstack-swarm-025/dsp-lab-private/src/dsp_lab/residual_antiderivative_candidate.py')
if not P.exists():
 P.parent.mkdir(parents=True,exist_ok=True);P.write_text((HERE/'private_candidate.py.txt').read_text())
spec=importlib.util.spec_from_file_location('candidate',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
k=.9;s=1-k
# Sound-specific analytic design matching runtime_dynamics.hpp in real arithmetic.
def residual(x):
 a=np.abs(x);d=np.maximum(a-k,0);return np.sign(x)*(s*np.tanh(d/s)-d)
def primitive(x):
 d=np.maximum(np.abs(x)-k,0);u=d/s
 return s*s*(np.logaddexp(u,-u)-np.log(2))-.5*d*d
def process(x):return m.residual_first_order(x,primitive,residual)
fs=48000;n=8192;t=signals.time_axis(fs,n);rows=[]
for amp in [.1,1.5]:
 for f in [83,997,9973,20000]:
  x=signals.tone(t,f,amp);y=process(x);ref=x+residual(x)
  rows.append(dict(amplitude=amp,frequency_hz=f,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),max_abs_vs_input=float(np.max(np.abs(y-x))),direct1x_metrics=compare(signals.stereo(ref),signals.stereo(y),fs)))
linear=all(r['max_abs_vs_input']==0 for r in rows if r['amplitude']==.1)
assert linear
# Complete impulse response below knee: no linear-path latency or droop.
x=np.zeros(256);x[31]=.5;assert np.array_equal(x,process(x))
# Opposite-polarity intervals expose residual cancellation and missed clipping.
x=np.tile([1.5,-1.5],4096);y=process(x);ref=x+residual(x)
nyquist=dict(input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),whole_metrics=compare(signals.stereo(ref),signals.stereo(y),fs),candidate_peak=float(np.max(np.abs(y))),curve_peak=float(np.max(np.abs(ref))),missed_clipped_samples=int(np.count_nonzero(np.abs(y)>1.000001)))
# Independent analytic residual r=x^3 yields half-sample correction response;
# dry x remains current, so no common integer latency can align both branches.
linear_residual_probe=signals.tone(t,20000,.1)
a=m.residual_first_order(linear_residual_probe,lambda z:.5*z*z,lambda z:z)
expected=linear_residual_probe+.5*(linear_residual_probe+np.r_[0,linear_residual_probe[:-1]])
contract_error=float(np.max(np.abs(a-expected)));assert contract_error<1e-12
out=dict(worker_id='025',question='Residual-only analytic antiderivative: preserve linear path without full ADAA droop?',kind='experiment',status='implemented_and_tested',method='Stationary knee0.9 float64 residual softclip(x)-x and even primitive; reset prior0; whole8192 samples48k, no warmup/trimming/fitting. Direct1x diagnostic reference only.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/025/run.py'],hashes={'runner':sha256(Path(__file__)),'private_shared_candidate':sha256(P),'actual_clip_source':sha256(Path('../dsp-lab/src/dsp_lab/include/dsp_lab/runtime_dynamics.hpp'))},contracts={'linear_path_exact':linear,'linear_impulse_exact':True,'analytic_residual_contract_max_abs':contract_error},results=rows,retained_failure=nyquist,latency={'dry_samples':0,'residual_low_frequency_samples':.5,'residual_linearized_response':'exp(-j*w/2)*cos(w/2)','common_latency_validated':False},conclusions=['Exact dry linear preservation verified below knee, unlike full first-order ADAA.','Rejected as transparent clipper replacement: opposite-polarity saturation cancels residual correction and exceeds transfer bounds.','No validated oversampled reference or quality-over1x claim.'],limits=['Standalone stationary float64 math only; actual production Float/FMA approximations not replicated','No complete plugin integration, CPU timing, hardware, ARM or listening','Automation, chunk state, nonfinite and cancellation robustness pending','No assertion of equivalent latency in nonlinear region'])
(HERE/'result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'contracts':out['contracts'],'failure':{k:v for k,v in nyquist.items() if k!='whole_metrics'}}))
