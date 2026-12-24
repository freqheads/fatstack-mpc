"""Fatstack-only duty fixtures; shared capture, signals, metrics and provenance."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256, write_json
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('matrix', ROOT/'experiments/oversampling-near1x-round2/coordinator/cpu.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
base=Path('/private/tmp/fatstack-stable-island-final')
candidate=Path('/private/tmp/fatstack-r2-uniform-clip/auto.dylib')
if not candidate.exists(): raise FileNotFoundError(candidate)
rate=48000
rows=[]
profiles={name:m.fatstack_workload(name,rate) for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot')}
# Numeric diagnostic, no melodic/rhythmic score: sustained noise plus stationary probes.
n=rate*4+13;t=signals.time_axis(rate,n)
v=signals.normal_noise(.25,n,seed=9301)+signals.tone(t,9973,.35)+signals.tone(t,91,.55)
for name in ('hot_from_start','quiet_hot_quiet'):
    w=v.copy()
    if name=='quiet_hot_quiet':
        w[(t<1)|(t>=3)]*=.015
        w[t<.031]=0
    w[t>=3.88]=0
    profiles[name]=(signals.stereo(w,-.37*w).astype('<f4'),[65,60,0])
for name,(x,controls) in profiles.items():
    for block in (128,511):
        args=SimpleNamespace(output=base,plugin=base/'island.dylib')
        ref,_=m.study.render(args,x,rate,block,controls,'8x')
        args.plugin=candidate
        y,trace=m.study.render(args,x,rate,block,controls,'8x')
        rows.append(dict(profile=name,block=block,frames=len(x),controls=controls,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),output_sha256=__import__('hashlib').sha256(y.tobytes()).hexdigest(),reference_sha256=__import__('hashlib').sha256(ref.tobytes()).hexdigest(),metrics=m.study.score(ref,y,rate),selected_trace=trace))
result=dict(worker_id='093',question='Quiet/hot duty-cycle recipe including sustained nonlinear input and startup; no CPU extrapolation',kind='experiment',status='measured',method='Actual complete native wrapper cold renders, same-topology fixed8x reference, untouched engineering gates; all original five tournament profiles plus two distinct duty witnesses. No clocks or benchmark task invoked.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/093/duty_quality.py'],source_hashes={str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__),ROOT/'experiments/oversampling-near1x-round2/coordinator/cpu.py',ROOT/'experiments/oversampling-near1x-round2/coordinator/tournament-plan.json',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py',ROOT/'experiments/adaptive-oversampling/run_study.py']},binary_hashes={str(p):sha256(p) for p in [base/'host',base/'island.dylib',candidate]},scalar_results=dict(cases=len(rows),passing=sum(r['metrics']['screen_pass'] for r in rows),timings=0,rate=rate),cases=rows,conclusion='See pass counts: preservation only, not quality improvement over1x or CPU evidence. Retain all failures.',limits=['Native AppleARM64, no actual MPC/listening/CPU evidence','Limiter-only prototype; upstream compressor remains base-rate','Selected-mode traces are not complete execution counters; never infer saved CPU from frames','Synthetic duty mix is not representative program material','Cold startup included in quality; future total-callback timing must separately retain startup and warmed steady-state distributions'],timing_recipe={'status':'planned only; root serial quiet window required','cohort':'Frozen tournament five profiles at128/511 unchanged; append hot_from_start and quiet_hot_quiet, never replace originals','references':['released1x','same-topology1x','same-topology2x','same-topology4x','same-topology8x'],'clock_scope':'Complete callback including detector/history/replay/transition/dispatch/output, no subtraction','startup':'Fresh instance and first callbacks reported separately alongside complete cold-output quality; sustained nonlinear middle must remain','warmed':'Use existing root adapter warmup and paired_order; retain raw CPU pairs and callback distributions where supported','prohibition':'No active-mode count or duty-fraction CPU extrapolation'},runnable_candidate_path=str(candidate))
write_json(Path(__file__).with_name('result.json'),result)
print(result['scalar_results'])
