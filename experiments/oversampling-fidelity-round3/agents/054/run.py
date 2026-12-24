from pathlib import Path
import json,subprocess,sys
import numpy as np
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
P=Path(__file__).resolve().parent; W=Path('/private/tmp/fatstack-r3-054'); R=P.parents[1]/'coordinator/results/balanced.json'
r=json.loads(R.read_text());cmd=next(c for c in r['commands'] if any(str(x).endswith('/sdk-test.cpp') for x in c));cmd=[str(P/'probe.cpp') if x.endswith('/sdk-test.cpp') else str(W/'probe') if x=='/private/tmp/fatstack-r3-balanced/test' else x for x in cmd];commands=[cmd];subprocess.run(cmd,check=True,capture_output=True)
rows=[];fail=[];art=[]
for rate in [44100,48000]:
 for profile in [0,1]:
  reference=None
  for block in [1,37,128,511,0]:
   path=W/f'{rate}-{profile}-{block}.f32';c=[str(W/'probe'),str(block),str(profile),str(rate),str(path)];commands.append(c);s=json.loads(subprocess.check_output(c));a=np.fromfile(path,dtype='<f4').reshape(2,8192,2);x,y=a
   if reference is None:reference=y.copy()
   d=y.astype(float)-reference.astype(float);bad=np.argwhere(y.view('u4')!=reference.view('u4'));row=dict(rate=rate,profile=profile,partition=block,**s,max_abs=float(abs(d).max()),rms=float(np.sqrt(np.mean(d*d))),unequal_words=int(len(bad)),first_mismatch=bad[0].tolist() if len(bad) else None,nonfinite=int(np.count_nonzero(~np.isfinite(y))),input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),raw_sha256=sha256(path),trace_sha256=sha256(Path(str(path)+'.jsonl')));rows.append(row);art.extend([path,Path(str(path)+'.jsonl')])
   if row['route_failures'] or row['work_failures'] or row['nonfinite'] or row['unequal_words']:fail.append(row)
hashes={str(p):sha256(p) for p in [P/'probe.cpp',P/'plan.json',P/'run.py',W/'probe',R,*Path('/private/tmp/fatstack-r3-balanced/src').glob('*.h'),Path('/private/tmp/fatstack-r3-balanced/src/Fatstack.cpp')]}
for v in cmd:
 p=Path(v)
 if p.is_file() and p.suffix=='.o':hashes[str(p)]=sha256(p)
for p in Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include').rglob('*.hpp'):hashes[str(p)]=sha256(p)
write_json(P/'result.json',dict(worker_id='054',question='Rapid cap changes with Color automation through actual SDK wrapper and variable partitions',kind='actual_sdk_wrapper_stress_falsification',status='complete_with_retained_failures' if fail else 'complete_pass_bounded',method=json.loads((P/'plan.json').read_text()),commands=commands,hashes=hashes,scalar_metrics=rows,full_failures=fail,summary=dict(records=len(rows),failed_records=len(fail),route_failures=sum(r['route_failures'] for r in rows),selected_work_failures=sum(r['work_failures'] for r in rows),max_partition_residual=max(r['max_abs'] for r in rows)),conclusion='Actual SDK dispatch is covered; partition and ceiling results remain separate. Read all retained failures before promotion.',limitations=['No quality-over-1x or independent alias reference conclusion.','Selected counters do not expose factors used during warm/replay; source policy audit required.','No CPU timing, listening, hardware or production claims.','Legacy chunk invariance not re-proved; previous actual BALANCED SDK suite retained by source/report hash.','No actual frequency-dependent group delay measurement; no fit used.'],artifacts=dict(runnable=str(P/'run.py'),raw_records=[str(p) for p in art])))
print(json.dumps({'records':len(rows),'failures':len(fail),'route_failures':sum(r['route_failures'] for r in rows),'work_failures':sum(r['work_failures'] for r in rows),'max_residual':max(r['max_abs'] for r in rows)}))
