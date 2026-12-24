from pathlib import Path
import json,subprocess,sys,hashlib
import numpy as np
A=Path(__file__).resolve().parent; C=A.parents[1]; W=Path('/private/tmp/fatstack-r3-057');W.mkdir(exist_ok=True)
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src');from dsp_lab.provenance import sha256,write_json
commands=[]; rows=[];fail=[];hashes={};template=(A/'probe.cpp').read_text()
for variant,stage,report in [('balanced',Path('/private/tmp/fatstack-r3-balanced'),C/'coordinator/results/balanced.json'),('sparse050',Path('/private/tmp/fatstack-r3-050'),C/'agents/050/result.json')]:
 data=json.loads(report.read_text());base=next(c for c in data['commands'] if any(str(v).endswith('/sdk-test.cpp') for v in c))
 for mode in ['adaptive','fixed']:
  source=W/f'{variant}-{mode}.cpp';source.write_text(template.replace('SOURCE',str(stage/'src/Fatstack.cpp')));binary=W/f'{variant}-{mode}';cmd=[str(source) if str(v).endswith('/sdk-test.cpp') else str(binary) if str(v)==str(stage/'test') else str(v) for v in base]
  if mode=='fixed':cmd=[v for v in cmd if v!='-DFATSTACK_ISLAND_AUTO=1']
  commands.append(cmd);q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
  for p in [source,binary,stage/'src/Fatstack.cpp',stage/'src/LimiterIsland.h',*list((stage/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('runtime_*fir*.hpp'))]:hashes[str(p)]=sha256(p)
  for rate in [44100,48000]:
   reference=None
   for initial,notify in [(4096,False),(1,True),(1,False)]:
    raw=W/f'{variant}-{mode}-{rate}-{initial}-{notify}.f32';cmd=[str(binary),str(rate),str(initial),str(int(notify)),str(raw)];commands.append(cmd);q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr;s=json.loads(q.stdout);out=np.fromfile(raw,dtype=np.float32)
    if reference is None:reference=out.copy()
    delta=out.astype(float)-reference.astype(float);row=dict(variant=variant,mode=mode,rate=rate,initial_capacity_request=initial,host_notifies_each_size=notify,**s,prepared_reference_max_abs=float(np.max(np.abs(delta))),prepared_reference_unequal_words=int(np.count_nonzero(out.view('u4')!=reference.view('u4'))),output_sha256=sha256(raw));rows.append(row)
    for gate in ['allocation_calls','guard_failures','nonfinite','reset_max_abs','prepared_reference_unequal_words']:
     if row[gate]:fail.append(dict(variant=variant,mode=mode,rate=rate,initial=initial,notify=notify,gate=gate,value=row[gate]))
    if row['parameters']!=17 or row['reported_delay']!=32:fail.append(dict(gate='sdk_contract',row=row))
write_json(A/'result.json',dict(worker_id='057',question='Actual callback capacity growth and odd final tails on balanced/current050 sparse',kind='actual_sdk_callback_capacity_contract',status='completed_with_failures' if fail else 'passed_bounded_contract',method='Actual SDK processReplacing with preprepared4096 versus preprepared1 and host size notifications or bounded internal chunking; fixed/adaptive builds; two reset passes; sequence1/37/128/511/4096/37/1/511/128/13. Counter instruments C++ new/new[] only during processReplacing; host dispatch allocations excluded.',commands=commands,hashes=hashes,scalar_metrics=rows,full_failures=fail,conclusion='See retained scalar failures. Size-change comparison uses identical callback partitions, avoiding known054 partition witness.',limitations=['Native macOS ARM64 correctness only; no CPU/device/listening claim.','Allocations counted through global C++ new/new[] overrides; direct malloc/aligned allocation not intercepted.','Initial full prepare intentionally occurs outside measured callback; no first-ever unprepared-host claim.','No cross-partition equivalence claim; known05444.1k partition issue investigated separately.','No new reusable API introduced; existing DSP Lab provenance used. Existing SDK legacy tests retained, not expanded here.'],artifacts=dict(runnable=str(A/'run.py'),stage=str(W))))
print('rows',len(rows),'failures',len(fail));print(json.dumps(fail))
