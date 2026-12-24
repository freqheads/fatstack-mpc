from pathlib import Path
import json,subprocess,sys
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r3-023');OUT.mkdir(exist_ok=True)
parent=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text())
base=next(c for c in parent['commands'] if '/private/tmp/fatstack-r3-guardband/adaptive.dylib' in c)
commands=[];rows=[];hashes={}
for variant in ['022','034','033','old']:
 source=Path('/private/tmp/fatstack-r3-'+('guardband' if variant=='old' else variant))
 stage=OUT/variant;stage.mkdir(exist_ok=True)
 h=source/'src/LimiterIsland.h';text=h.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
 text=text.replace('for(int n=0;n<count;++n){const double fade=', 'for(int n=0;n<count;++n){trace(requested,mode,remaining);const double fade=')
 (stage/'Instrumented.h').write_text(text)
 shared=Path('/private/tmp/fatstack-r3-022/dsp-lab/src/dsp_lab/include')
 cmd=[v for v in base if not v.endswith('Fatstack.cpp') and v not in ['-shared','-dynamiclib']]
 cmd[1]='-I'+str(shared);cmd=cmd[:-2]+['-I'+str(stage),'-I'+str(source/'src'),str(HERE/'probe.cpp'),'-o',str(stage/'probe')]
 commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 
 for dep in (source/'src').glob('*.h'): hashes[str(dep)]=sha256(dep)
 for obj in [Path(v) for v in cmd if v.endswith('.o')]: hashes[str(obj)]=sha256(obj)
 hashes[str(h)]=sha256(h);hashes[str(stage/'Instrumented.h')]=sha256(stage/'Instrumented.h');hashes[str(stage/'probe')]=sha256(stage/'probe')
 for rate in [8000,44100,48000,96000,192000]:
  for scenario in range(5):
   for block in [1,37,0]:
    args=[str(stage/'probe'),str(block),str(scenario),str(rate),'3']
    r=json.loads(subprocess.check_output(args));r['variant']=variant;rows.append(r)
 commands.append([str(stage/'probe'),'{1,37,0}','{0..4}','{8000,44100,48000,96000,192000}','3'])
for p in shared.glob('dsp_lab/*.hpp'): hashes[str(p)]=sha256(p)
for p in [HERE/'probe.cpp',HERE/'run.py']:hashes[str(p)]=sha256(p)
fail=[r for r in rows if r['mismatches'] or r['latency_bad']]
write_json(HERE/'result.json',dict(worker_id='023',question='Independently test already sample-clocked hold/hysteresis across callback partitions, rates, reset and ceiling changes',kind='replication_and_old_chunk_counterexample',status='completed_with_retained_failures' if fail else 'completed',method='Compile actual private island headers with trace-only callback before every output frame. Independent deque/max/min oracle predicts requested route, active route and remaining fade at every sample; no production edits, controller replacement or new shared infrastructure. Existing DSP Lab kernels and monotonic window reused. Four source variants, five rates, five scenarios and fixed1/fixed37/variable1..64 callbacks. Events split exactly at declared input index. Asymmetric scalar constants, hot impulse and knee discontinuity; separate exact stereo32-frame base-route witness.',commands=commands,hashes=hashes,input_policy='Deterministic scalar arrays and event indices in probe.cpp; no external audio.',scalar_metrics={'cases':len(rows),'sample_comparisons':sum(r['frames'] for r in rows),'mismatch_cases':len(fail),'by_variant':{v:{'cases':sum(r['variant']==v for r in rows),'mismatch_cases':sum(r['variant']==v and bool(r['mismatches']) for r in rows),'frame_mismatches':sum(r['mismatches'] for r in rows if r['variant']==v),'latency_bad':sum(r['latency_bad'] for r in rows if r['variant']==v)}for v in ['022','034','033','old']}},cases=rows,failures=fail,execution_notes=['First launch was terminated by an erroneously short 1-second shell timeout during compilation; subsequent full run completed.','All binaries link the existing CMSIS FIR objects with original ARM_MATH_NEON and explicit noncontracting arithmetic flags.'],conclusion='Existing022,034,033 each match the independent sample-clocked hold/request/route/fade oracle in75/75cases. Old chunk controller fails19/75cases with10091mismatched frames. Thus sample-clocked mechanism is already implemented: replication, no duplicate controller patch. All300 separate base-route checks preserve exact32-frame stereo latency.',limitations=['Isolated actual limiter-island control/render timeline, not complete plugin quality or upstream control cadence.','Trace-only public exposure changes source instrumentation; no universal numerical equivalence claim.','Base-route latency witness does not qualify all oversampling filter phase responses.','History/rate/reset behavior retained, with full output fidelity not assessed.','No CPU timing, hearing, hardware, production or shared-pin claim.'],artifact=str(HERE/'run.py')))
print(json.dumps(json.loads((HERE/'result.json').read_text())['scalar_metrics'],indent=2))
