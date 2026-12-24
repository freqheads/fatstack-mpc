from pathlib import Path
import json,shutil,subprocess,difflib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-053');B=Path('/private/tmp/fatstack-r3-balanced')
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
p=O/'src/LimiterIsland.h';old=p.read_text();new=old.replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic: // PRIVATE test-only member visibility; arithmetic unchanged',1);p.write_text(new)
(A/'visibility.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='balanced/LimiterIsland.h',tofile='053/LimiterIsland.h')))
plan={'frozen_before_execution':True,'drops':[[3,2],[3,1],[2,1]],'callback_frames':[1,37,128,511],'event_frames':[1537,2048],'length':4096,'gates':{'exact_warmed_target_all_samples':0,'above_cap_paths':0},'window':'All 512 samples after hard decrease plus complete untrimmed record, including startup, knee/gain events, silence and tails. No fitted alignment.','reference':'Independent continuously rendered old and target actual Path; concatenate old before event, warmed target from event. Not a fade oracle; no above-cap old-path allowance.'};write_json(A/'plan.json',plan)
data=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))
cmd=next(c[:] for c in data['commands'] if '-DFATSTACK_ISLAND_AUTO=1' in c and '-dynamiclib' in c)
cmd=[x for x in cmd if x not in ['-shared','-dynamiclib']];cmd[cmd.index(str(B/'src/Fatstack.cpp'))]=str(A/'probe.cpp');cmd[cmd.index('-o')+1]=str(O/'probe');commands=[cmd];q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
rows=[];art=[]
for old,cap in plan['drops']:
 for block in plan['callback_frames']:
  for event in plan['event_frames']:
   raw=O/f'{old}-{cap}-{block}-{event}.f32';run=[str(O/'probe'),str(old),str(cap),str(block),str(event),str(raw)];commands.append(run);q=subprocess.run(run,capture_output=True,text=True);assert q.returncode==0,q.stderr
   x=np.fromfile(raw,np.float32).reshape(-1,6);e=x[:,2:4].astype(float)-x[:,4:6];w=e[event:event+512]
   rows.append(dict(old_factor=1<<old,ceiling_factor=1<<cap,callback_frames=block,event_frame=event,raw_sha256=sha256(raw),input_sha256=__import__('hashlib').sha256(x[:,:2].tobytes()).hexdigest(),max_abs_whole=float(abs(e).max()),rms_whole=float(rms(e)),max_abs_512=float(abs(w).max()),rms_512=float(rms(w)),unequal_512=int(np.count_nonzero(w)),max_abs_after512=float(abs(e[event+512:]).max()),first_mismatch=int(np.flatnonzero(np.any(e!=0,axis=1))[0]) if np.any(e!=0) else None,**json.loads(q.stdout)));art.append(raw)
files=[Path(__file__),A/'probe.cpp',A/'plan.json',O/'probe',B/'adaptive.dylib',B/'src/LimiterIsland.h',O/'src/LimiterIsland.h',*sorted((B/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp'))]
files += [p for folder in [B/'src',O/'src'] for p in folder.glob('*') if p.is_file()]
files += [Path(x) for x in cmd if x.endswith('.o')]
fail=[r for r in rows if r['max_abs_whole'] or r['cap_failures']]
write_json(A/'result.json',dict(worker_id='053',question='Hard ceiling decrease against independent warmed target across all fade-window samples',kind='actual_balanced_Path_handover_falsification',status='complete_with_retained_failures' if fail else 'complete',method=plan,reported_delay_frames=32,actual_phase_measurement='Not measured; no alignment fit.',source_visibility_only=all(a.name=='LimiterIsland.h' or sha256(a)==sha256(O/'src'/a.name) for a in (B/'src').glob('*') if a.is_file()),commands=commands,hashes={str(p):sha256(p) for p in files},scalar_metrics=rows,full_failures=fail,conclusion=f'{len(rows)} records; {len(fail)} fail strict whole-record warmed reference equality. See 512-sample metrics. Hard decreases cancel fade and never retain above-cap old route.',limitations=['Actual balanced SDK-included Path/island execution; not full wrapper audio comparison.','Scalar capture with callback begin events; no claim for bulk capture equivalence.','Raw records retain startup and tails; input is adversarial nonmusical numeric stimulus.','32-frame declared base alignment; actual frequency-dependent phase/group delay not measured. No fitted delay used.','No universal quality, inaudibility, CPU, hardware or production readiness claim.'],artifacts={'runnable':str(Path(__file__)),'raw_records':[str(p) for p in art]}))
print(json.dumps({'records':len(rows),'failures':len(fail),'max512':max(r['max_abs_512'] for r in rows),'cap_failures':sum(r['cap_failures'] for r in rows)}))
