"""Bounded startup/control-event reference convergence; complete records primary."""
import sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json,toolchain
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as s
OUT=Path('/private/tmp/fatstack-swarm-008')
libs={32:Path('/private/tmp/fatstack-swarm-001/32.dylib'),64:Path('/private/tmp/fatstack-swarm-005/64.dylib'),128:Path('/private/tmp/fatstack-swarm-005/128.dylib')}
rate=48000
report=dict(worker_id='008',question='Whole-record versus separately labeled startup/knee-automation convergence on32/64/128 references',kind='experiment',status='measured',method='Existing production-ABI host, synthetic high_sine fixture, fresh instance each render; fixed nominal8x maps to private reference factor. All complete Float outputs retained, no gain/delay fitting. Secondary contiguous windows do not replace primary score.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/008/startup.py'],toolchain=toolchain(),source_hashes={str(p.relative_to(ROOT)):sha256(p) for p in [ROOT/'experiments/adaptive-oversampling/run_study.py',ROOT/'experiments/stable-oversampling/auto_host.cpp',Path(__file__)]},binary_hashes={str(k):sha256(v) for k,v in libs.items()},host_hash=sha256('/private/tmp/fatstack-stable-island-final/host'),results=[])
# Fixed labels set before measurement; overlapping startup/window scores secondary only.
windows={'startup_with_initial_silence':(0,.10),'established_pre_event':(.10,.75),'control_event':(.75,.85),'release_and_tail':(.85,1.)}
for case,controls,events in [('constant',[90,95,12],False),('knee_and_drive_automation',[10,0,0],True)]:
 x=s.fixture('high_sine',rate,1.)
 np.save(OUT/(case+'-input.npy'),x)
 outputs={};traces={}
 for f,p in libs.items():
  outputs[f],traces[f]=s.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=p),x,rate,128,controls,'8x',events=events)
  np.save(OUT/(case+'-'+str(f)+'.npy'),outputs[f])
 row=dict(case=case,frames=len(x),rate=rate,block=128,initial_controls_fatness_color_gain_db=controls,events='at .75s Fatness90 Color95 Gain12dB' if events else None,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_sha256={str(f):hashlib.sha256(y.tobytes()).hexdigest() for f,y in outputs.items()},traces=traces,comparisons={})
 for a,b in [(32,64),(64,128),(32,128)]:
  whole=s.score(outputs[b],outputs[a],rate)
  pair={'whole_record':whole,'secondary_windows':{}}
  for name,(start,end) in windows.items():
   lo,hi=round(start*rate),round(end*rate)
   pair['secondary_windows'][name]={'frame_interval_half_open':[lo,hi],**s.score(outputs[b][lo:hi],outputs[a][lo:hi],rate)}
  residual=outputs[a].astype(float)-outputs[b].astype(float)
  pair['whole_record_max_abs_frame']=int(np.unravel_index(np.abs(residual).argmax(),residual.shape)[0])
  row['comparisons'][f'{a}_vs_{b}']=pair
 report['results'].append(row)
 write_json(Path(__file__).with_name('result.json'),report)
 print(case,[(k,v['whole_record']['screen_pass'],v['whole_record']['residual_peak_dbfs']) for k,v in row['comparisons'].items()],flush=True)
report['conclusions']=['Whole-record engineering gates remain unchanged (-70dBFS RMS, -45dBFS peak, -55dBFS worst10ms,60dB SNR when reference active). Secondary window gates label diagnostics only.','See recorded passes/failures; no startup or automation samples excluded.']
report['limits']=['Two one-second synthetic cases at48kHz/block128 only; no listening, real program material, CPU timing, ARM or MPC execution.','Automation changes Fatness and Gain together with Color; control-event findings do not isolate knee alone.','Shared finite-support resampling bias remains possible even when references converge.']
write_json(Path(__file__).with_name('result.json'),report)
