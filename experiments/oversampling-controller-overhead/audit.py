"""Post-run count/hash/word/CPU arithmetic closure; no new execution."""
from pathlib import Path
import itertools,json,statistics
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[1];native=json.loads((A/'validation.json').read_text());device=json.loads((A/'device.json').read_text());plan=json.loads((A/'DEVICE-PLAN.json').read_text());old=json.loads((R/'experiments/oversampling-promotion-checks/arm64-recovery/benchmark-prepare.json').read_text())
assert native['status']=='complete_exact'and len(native['comparisons'])==384 and len(native['host_qualification'])==8
assert all(r['unequal_words']==0 and r['trace_exact']and r['nonfinite_words']==0 for r in native['comparisons'])
assert device['status']=='complete'and device['cold_status']=='pass'and device['cleanup']['removed']and not device['errors']
assert plan['files']['parent.so']['sha256']==old['files']['adaptive.so']['sha256']
fixtures={r['name']:r for r in plan['fixtures']};keys={}
for c in device['captures']:
 key=(c['scope'],c['fixture'],c['block'],c['library'],c['policy']);assert key not in keys;keys[key]=c
 assert c['returncode']==0 and c['nonfinite_words']==0 and c['bytes']==fixtures[c['fixture']]['frames']*8
expected=set(itertools.product(['host','process-host'],fixtures,[128,511],['parent.so','candidate.so'],range(4)));assert set(keys)==expected and len(keys)==256
for f in fixtures:
 for b in [128,511]:
  for policy in range(4):assert len({keys[(s,f,b,lib,policy)]['sha256']for s in ['host','process-host']for lib in ['parent.so','candidate.so']})==1
assert len(device['wrap_checks'])==16 and all(c['returncode']==0 and c['result']['verified']for c in device['wrap_checks'])
expected={(s,f,b,ref)for s in ['host','process-host']for f,v in fixtures.items()if v['rate']==48000 for b in [128,511]for ref in ['parent.so','released.so']};seen=set();ranges={};one={};error=0
for row in device['timings']:
 key=(row['scope'],row['fixture'],row['block'],row['reference']);assert key not in seen;seen.add(key);assert len(row['pairs'])==4;ratios=[]
 for i,p in enumerate(row['pairs']):
  assert p['order']==(['reference','candidate']if i%2==0 else['candidate','reference'])
  for label,run in p['runs'].items():
   assert run['returncode']==0 and run['result']['cpu_seconds']>0 and run['result']['iterations']==2048 and run['result']['warmup_iterations']==64
  ratios.append(p['runs']['candidate']['result']['cpu_seconds']/p['runs']['reference']['result']['cpu_seconds'])
 median=statistics.median(ratios);error=max(error,abs(median-row['median_candidate_over_reference_cpu']));assert error<1e-12
 target=ranges if row['reference']=='parent.so'else one;target.setdefault(row['case'],[]).append(median)
assert seen==expected and len(seen)==32
report=dict(status='pass',counts=dict(native_exact_audio_and_counter_comparisons=384,extended_host_qualifications=8,finite_target_renders=256,target_exact_parent_and_cross_scope_groups=64,wrapped_input_checks=16,cpu_comparisons=32,alternating_pairs=128,timed_batches=256),cpu_ratio_recalculation_error=error,relative_to_parent={k:dict(min=min(v),max=max(v),cpu_saving_percent_range=[100*(1-max(v)),100*(1-min(v))])for k,v in ranges.items()},relative_to_released1x={k:dict(min=min(v),max=max(v))for k,v in one.items()},source='Post-run independent recount; not a prospective output freeze.',evidence={p.name:sha256(p)for p in[A/'PLAN.json',A/'build.json',A/'VALIDATION-PLAN.json',A/'validation.json',A/'TARGET-BUILD-PLAN.json',A/'target-build.json',A/'DEVICE-PLAN.json',A/'device.json']},cleanup=device['cleanup'],limits=['Small48k CPU pilot with four pairs, not statistical significance or44.1k CPU qualification.','Both wrapper policies on native reuse existing vendor objects. Actual target runs ARM64 only.','Counter preservation native; target uses full output hashes and wrapped-input host checks.','No app installation/restart/listening or production promotion.'])
write_json(A/'AUDIT.json',report);print(json.dumps({k:report[k]for k in ['counts','relative_to_parent','relative_to_released1x']},indent=2))
