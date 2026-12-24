"""Rate cohort audit: measured fidelity and mode occupancy, never CPU timing."""
import sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
CAP=Path('/private/tmp/fatstack-stable-island-final')
REF=Path('/private/tmp/fatstack-swarm-001/64.dylib')
def render(x,rate,mode,plugin):
 return study.render(SimpleNamespace(output=CAP,plugin=plugin),x,rate,128,[55,35,0],mode,False)
rows=[]
for rate in (44100,48000,96000,192000):
 t=signals.time_axis(rate,round(rate*.9))
 for probe in ('quiet_absolute','hot_absolute','hot_relative'):
  freq=9973.137 if probe!='hot_relative' else rate*.37139
  amp=.012 if probe=='quiet_absolute' else .55
  v=signals.tone(t,freq,amp)+signals.tone(t,317.173,amp*.3)
  x=signals.stereo(v,-v*.79);x[t<.031]=0;x[t>.78]=0
  ref,_=render(x,rate,'8x',REF)
  out={};traces={}
  for mode in ('1x','2x','4x','8x','auto'):
   out[mode],traces[mode]=render(x,rate,'8x' if mode=='auto' else mode,CAP/('auto.dylib' if mode=='auto' else 'island.dylib'))
  for mode,y in out.items():
   trace=traces[mode];frames=trace.get('actual_mode_frames')
   rows.append(dict(rate=rate,probe=probe,mode=mode,frequency_hz=freq,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_sha256=hashlib.sha256(y.tobytes()).hexdigest(),reference_sha256=hashlib.sha256(ref.tobytes()).hexdigest(),reference_metrics=study.score(ref,y,rate),fixed8_metrics=study.score(out['8x'],y,rate),selection=trace,high_rate_samples_proxy=None if not frames else sum(f*n for f,n in zip((1,2,4,8),frames)),proxy_limit='Factor-weighted occupancy only; excludes FIR/core/detector/replay/crossfade costs and is not CPU.'))
write_json(HERE/'raw.json',{'cases':rows})
summary=[]
for rate in (44100,48000,96000,192000):
 for probe in ('quiet_absolute','hot_absolute','hot_relative'):
  group={r['mode']:r for r in rows if r['rate']==rate and r['probe']==probe}
  a=group['auto'];summary.append(dict(rate=rate,probe=probe,auto_reference_residual_dbfs=a['reference_metrics']['residual_rms_dbfs'],fixed1_reference_residual_dbfs=group['1x']['reference_metrics']['residual_rms_dbfs'],improvement_over_1x_db=group['1x']['reference_metrics']['residual_rms_dbfs']-a['reference_metrics']['residual_rms_dbfs'],auto_fixed8_screen=a['fixed8_metrics']['screen_pass'],mode_frames=a['selection'].get('actual_mode_frames'),safety_upshifts=a['selection'].get('safety_upshifts')))
write_json(HERE/'result.json',dict(worker_id='036',question='Rate-aware selection benefit/cost at 44.1/48/96/192k',kind='audit',status='measured',method='60 actual candidate renders plus 12 fixed64 references; same controls, block128, full .9s stereo record including startup/tail. No fitted gain/delay or samples omitted. Three synthetic diagnostic recipes. Fixed64 is limiter-only shared-topology reference, not alias-free ground truth.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/036/run.py'],hashes={str(p):sha256(p) for p in (Path(__file__),ROOT/'experiments/adaptive-oversampling/run_study.py',CAP/'host',CAP/'auto.dylib',CAP/'island.dylib',REF)},scalar_results=summary,conclusions=['Rates are stratified by actual waveform fidelity and measured mode occupancy; no factor-only sample-rate selection rule is qualified.','CPU cost and rate-specific policy promotion remain pending serial total-plugin benchmark execution.'],limits=['Small synthetic cohort; no hardware, listening, CPU timings, ceiling integration or saved-state migration.','64x reference shares FIR family and upstream base-rate core; convergence is not established by this worker.','Existing auto only selects2x/8x; this audit implements no new controller.','Occupancy proxy is not a CPU model; detector, replay, transitions, FIR and host-rate core must be included in serial costs.']))
print(json.dumps(summary,indent=2))
