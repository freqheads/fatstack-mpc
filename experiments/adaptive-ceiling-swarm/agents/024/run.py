from pathlib import Path
import sys, json, importlib.util
import numpy as np
from dsp_lab import signals
from dsp_lab.waveform import compare
from dsp_lab.provenance import sha256
from dsp_lab.metrics import db,rms
P=Path('/private/tmp/fatstack-swarm-024/dsp-lab-private/src/dsp_lab/antiderivative_candidate.py')
spec=importlib.util.spec_from_file_location('candidate',P); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
k=.9;s=1-k
# Exact real-valued curve in runtime_dynamics.hpp; Float/fma rounding not replicated.
def curve(x):
 a=np.abs(x);return np.copysign(np.where(a<k,a,k+s*np.tanh((a-k)/s)),x)
def primitive(x):
 a=np.abs(x); u=np.maximum(a-k,0)/s
 return np.where(a<=k,.5*a*a,.5*k*k+k*np.maximum(a-k,0)+s*s*(np.logaddexp(u,-u)-np.log(2)))
# Includes repeated samples, crossing knee, signs and saturation.
grid=np.array([-4.,-1.,-.9001,-.7,0,.5,.8999,1.,4.]);h=1e-6
err=float(np.max(np.abs((primitive(grid+h)-primitive(grid-h))/(2*h)-curve(grid))))
assert err<1e-8
assert np.max(np.abs(m.first_order(np.full(2048,.5),primitive,curve)[1:]-.5))<1e-10
rows=[];fs=48000;n=8192;t=signals.time_axis(fs,n)
for amp in [.1,1.5]:
 for f in [83,997,9973,20000]:
  x=signals.tone(t,f,amp);y=m.first_order(x,primitive,curve);ref=curve(x)
  rows.append(dict(amplitude=amp,frequency_hz=f,whole_unfitted_vs_direct1x=compare(signals.stereo(ref),signals.stereo(y),fs),linear_gain_db=float(db(abs(np.cos(np.pi*f/fs)))) if amp==.1 else None))
out=dict(worker_id='024',question='Actual soft-clip analytic first antiderivative including linear response/latency',kind='experiment',status='implemented_and_tested',method='Stationary knee0.9 float64 analytic primitive; first divided difference with midpoint fallback; reset prior input0; complete8192 samples at48k no fitting/trimming. Direct1x is a diagnostic comparison, NOT high-quality reference.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/024/run.py'],hashes={'runner':sha256(Path(__file__)),'private_shared_candidate':sha256(P),'actual_clip_source':sha256(Path('../dsp-lab/src/dsp_lab/include/dsp_lab/runtime_dynamics.hpp'))},contracts={'primitive_derivative_max_abs':err,'constant_input':True},results=rows,latency={'linear_low_frequency_samples':.5,'response':'exp(-j*w/2)*cos(w/2)','reported_plugin_latency':'not integrated'},conclusions=['Candidate rejected as transparent replacement: linear passband droop exists below knee; ~11.74dB attenuation at20k/48k plus half-sample delay.','No quality-over1x or totalCPU-near1x claim established.'],limits=['Standalone stationary clip only, not complete plugin','No CPU timing, ARM, hardware or listening','No128x comparison; supplied reference shares filter bias and upstream alias','Float/FMA, knee automation, nonfinite policies and cancellation robustness pending'])
Path(__file__).with_name('result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'contracts':out['contracts'],'linear20k_gain_db':rows[3]['linear_gain_db']}))
