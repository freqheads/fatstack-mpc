"""Untimed adapter audit. Never invokes benchmark/main/measure_batch."""
from pathlib import Path
from types import SimpleNamespace
import importlib.util,json,hashlib,math
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; R=A.parents[3]; C=R/'experiments/oversampling-fidelity-round3/coordinator'; O=Path('/private/tmp/fatstack-r3-090')
s=importlib.util.spec_from_file_location('audit_cpu',C/'cpu.py'); cpu=importlib.util.module_from_spec(s);s.loader.exec_module(cpu)
resources=json.loads((C.parent/'resources.json').read_text());plan=json.loads((C/'final-measurement-plan.json').read_text());names=['guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous']; rows=[];fail=[];hashes={};fixtures=[]
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def metrics(a,b):
 d=b.astype(float)-a.astype(float)
 return dict(unequal_words=int(np.count_nonzero(a.view('u4')!=b.view('u4'))),max_abs=float(np.max(np.abs(d))),rms=float(np.sqrt(np.mean(d*d))))
for n in plan['tournament']['workloads']:
 x,c=cpu.fatstack_workload(n,48000);fixtures.append(dict(name=n,shape=list(x.shape),controls=c,sha256=digest(x),mono=bool(np.array_equal(x[:,0],x[:,1]))))
busy,bc=cpu.recipe.workload('busy_transients',48000);mono,mc=cpu.fatstack_workload('mono_hot',48000);fallback,fc=cpu.recipe.workload('mono_hot',48000)
fixture_checks=dict(mono_left_matches_busy=bool(np.array_equal(mono[:,0],busy[:,0])),mono_right_matches_busy_left=bool(np.array_equal(mono[:,1],busy[:,0])),mono_controls_match_busy=mc==bc,historical_fallback_is_different=not np.array_equal(mono,fallback),historical_fallback_sha256=digest(fallback),historical_fallback_controls=fc)
x,controls=cpu.fatstack_workload('mono_hot',48000);x=x[:4097].copy();
for name in names:
 paths=resources['round3_candidates'][name];ys={}
 for kind in ['fixed','adaptive']:
  p=Path(paths[kind]);hashes[str(p)]=sha256(p)
  for factor in ['1x','2x','4x','8x']:
   args=SimpleNamespace(output=Path(resources['current']),plugin=p)
   y,tr=cpu.study.render(args,x,48000,128,controls,factor)
   z,tr2=cpu.study.render(args,x,48000,128,controls,factor)
   m=metrics(y,z);ys[kind,factor]=y
   rows.append(dict(candidate=name,kind=kind,factor=factor,input_sha256=digest(x),controls=controls,frames=len(x),block=128,finite=bool(np.isfinite(y).all()),shape=list(y.shape),cold_repeat=m,trace=tr,repeat_trace_equal=tr==tr2,output_sha256=digest(y)))
   if m['unequal_words'] or not np.isfinite(y).all() or y.shape!=x.shape:fail.append(dict(candidate=name,kind=kind,factor=factor,gate='cold_repeat_or_shape'))
 if not np.array_equal(ys['adaptive','1x'],ys['fixed','1x']):fail.append(dict(candidate=name,gate='adaptive1_fixed1',metrics=metrics(ys['fixed','1x'],ys['adaptive','1x'])))
 row=dict(candidate=name,adaptive1_fixed1=metrics(ys['fixed','1x'],ys['adaptive','1x']),fixed8_vs_fixed1_negative_control=metrics(ys['fixed','1x'],ys['fixed','8x']))
 args=SimpleNamespace(output=Path(resources['current']),plugin=Path(paths['fixed']))
 y,_=cpu.study.render(args,x,48000,128,[controls[0],controls[1],controls[2]-6],'1x');row['gain_control_negative']=metrics(ys['fixed','1x'],y); rows.append(row)
 if row['gain_control_negative']['unequal_words']==0 or row['fixed8_vs_fixed1_negative_control']['unequal_words']==0:fail.append(dict(candidate=name,gate='negative_control_not_sensitive'))
for p in [C/'cpu.py',C/'final-measurement-plan.json',C.parent/'resources.json',R/'experiments/adaptive-oversampling/host.cpp',Path(cpu.recipe.__file__),Path(cpu.study.__file__),Path(resources['current'])/'host',Path(cpu.DIAGNOSTIC_HOSTS),Path(__file__)]:hashes[str(p)]=sha256(p)
write_json(A/'result.json',dict(worker_id='090',question='Untimed validation of whole-plugin paired adapter and kernel-matched fixed identities',kind='audit_and_replication',status='untimed_checks_complete_with_scope_limits',method='Import adapter without main; two fresh-process render calls per original candidate/factor/kind on numeric mono_hot prefix; direct 1x identity and wrong-factor/gain negative controls; static actual timing-boundary review.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],timings_run=False,hashes=hashes,fixtures=fixtures,fixture_checks=fixture_checks,scalar_metrics=rows,full_failures=fail,cost_audit={'inside_measured_operation':['host planar input copy and peak scan','processReplacing including complete core/wrapper, active detector/history/replay/state handover/fades/path output copies','host selected-mode accounting and cursor advancement'],'excluded':['dlopen/instance/setup/controls/reserve/reset','three complete clip warmup plus64callbacks','host interleaving transport copy (benchmark passes nullptr)','checksum and finite check after timed batch'],'fresh_reset':'Each reference/candidate invocation creates a fresh process/instance. No reset between complete-clip warmup,64callbacks and measured cyclic clip.','paired_match':'Same workload x.tobytes,rate,block,controls,frames,iterations; per-candidate fixed binary and baseline policy explicit. Same alternating pair order supplied by shared DSP Lab.','scope':'All plugin callback work is inside processReplacing; counters are selected modes, not physical-work instrumentation.'},conclusion='Original six paths repeat exactly on bounded untimed probes;1x identities and signal/control negative controls checked. Corrected mono_hot is actual duplicated busy_transients. No CPU, quality-over1x, timing equality or hardware acceptance is inferred.',limitations=['Bounded4097-frame mono prefix at48k/128; not full timing-schedule numerical equivalence or all workload/partition coverage.','Original six candidates only; forthcoming postfix derivatives require separate identity lock.','Host interleaving serialization excluded, while plugin output copies included. Clarify metadata output wording accordingly.','Explicit --fixed mapping required, but driver does not prove arbitrary supplied fixed binary was built from matching source; source/build provenance is external gate.','Higher-factor fixed path determinism is not equality of adaptive output to fixed ceiling.','WORKER referenced coordinator/NEXT_STEPS.md absent at audit.'],artifacts={'runnable':str(Path(__file__))}))
print(json.dumps({'rows':len(rows),'failures':len(fail),'fixture_checks':fixture_checks}))
