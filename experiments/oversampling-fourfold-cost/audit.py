"""Independent post-run MPC4x count/hash/control/ratio audit; no new execution."""
from pathlib import Path
import itertools,json,math,statistics
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[1];p=json.loads((A/'PLAN.json').read_text());r=json.loads((A/'device.json').read_text());assert r['status']=='complete'and r['cold_status']=='pass'and r['cleanup']['removed']and not r['errors'];assert r['plan_sha256']==sha256(A/'PLAN.json')
fixtures={f['name']:f for f in p['fixtures']};configs=[('released.so',0),('candidate.so',0),('candidate.so',2),('candidate.so',3),('fixed.so',2)];expected={(s,f,b,lib,mode)for s in p['scopes']for f in fixtures for b in p['callbacks']for lib,mode in configs};seen={}
for c in r['captures']:
 key=(c['scope'],c['fixture'],c['block'],c['library'],c['policy']);assert key not in seen;seen[key]=c;assert c['returncode']==0 and c['nonfinite_words']==0 and c['bytes']==fixtures[c['fixture']]['frames']*8
assert set(seen)==expected and len(seen)==160
for key,c in seen.items():assert c['sha256']==seen[('process-host'if key[0]=='host'else'host',*key[1:])]['sha256']
for f in fixtures:
 for b in p['callbacks']:assert seen[('host',f,b,'released.so',0)]['sha256']==seen[('host',f,b,'candidate.so',0)]['sha256']
checks=r['checks'];assert len(checks)==80
anchors=[c for c in checks if c['check']=='release1x_anchor'];matched=[c for c in checks if c['check']=='adaptive4_vs_fixed4'];descriptive=[c for c in checks if c['check']=='four_vs_eight_descriptive_only'];wrap=[c for c in checks if c['check']=='wrapped_input_schedule']
assert len(anchors)==16 and all(c['metrics']['unequal_float_words']==0 for c in anchors)
assert len(matched)==16 and all(c['metrics']['screen_pass']for c in matched)
assert len(descriptive)==16 and len(wrap)==32 and all(c['returncode']==0 and c['result']['verified']for c in wrap)
expected={(s,f,b,comp['label'])for s in p['scopes']for f in fixtures for b in p['callbacks']for comp in p['comparators']};seen=set();results={};raw_medians=[];maxerror=0
for row in r['timings']:
 key=(row['scope'],row['fixture'],row['block'],row['reference']);assert key not in seen;seen.add(key);assert len(row['pairs'])==4;values=[]
 for i,pair in enumerate(row['pairs']):
  assert pair['order']==(['reference','candidate']if i%2==0 else['candidate','reference'])
  for label,sample in pair['runs'].items():
   assert sample['returncode']==0;s=sample['result'];assert s['iterations']==2048 and s['warmup_iterations']==64 and s['cpu_seconds']>0 and math.isfinite(s['cpu_seconds'])and s['wall_seconds']>0
   policy=2 if label=='candidate'else row['reference_policy'];library='candidate.so'if label=='candidate'else row['reference_library'];command=sample['command'];assert './'+library in command and (' '+str(policy)+' 0 '+str(fixtures[row['fixture']]['frames'])+' 2048')in command
  values.append(pair['runs']['candidate']['result']['cpu_seconds']/pair['runs']['reference']['result']['cpu_seconds'])
 value=statistics.median(values);maxerror=max(maxerror,abs(value-row['median_candidate_over_reference_cpu']));assert maxerror<1e-12;results.setdefault(row['case'],{}).setdefault(row['reference'],[]).append(value);raw_medians.append(dict(scope=row['scope'],case=row['case'],rate=row['rate'],block=row['block'],reference=row['reference'],median=value,pair_ratios=values))
assert seen==expected and len(seen)==96
summary={}
for case,refs in results.items():
 one=refs['released1x'];eight=refs['adaptive8x'];fixed=refs['fixed4x'];summary[case]=dict(cpu_vs_released1x=[min(one),max(one)],extra_cpu_percent=[100*(min(one)-1),100*(max(one)-1)],cpu_vs_adaptive8x=[min(eight),max(eight)],saving_vs_adaptive8x_percent=[100*(1-max(eight)),100*(1-min(eight))],cpu_vs_fixed4x=[min(fixed),max(fixed)])
old=json.loads((R/'experiments/oversampling-controller-overhead/DEVICE-PLAN.json').read_text());assert p['files']['candidate.so']['sha256']==old['files']['candidate.so']['sha256']
report=dict(status='pass',counts=dict(complete_finite_renders=160,exact_cross_scope_pairs=80,exact_release1x_anchors=16,matched4x_engineering_screens=16,wrapped_schedule_input_checks=32,descriptive_4_vs_8_measurements=16,cpu_comparisons=96,alternating_pairs=384,timed_batches=768),cpu_median_recalculation_maxerror=maxerror,by_case=summary,comparison_medians=raw_medians,descriptive_only_4_vs_8=dict(screen_pass_count=sum(c['metrics']['screen_pass']for c in descriptive),cases=16,meaning='Existing waveform engineering screen against different ceiling, not audibility, selected-factor fidelity or a CPU gate.'),cleanup=r['cleanup'],evidence={q.name:sha256(q)for q in[A/'PLAN.json',A/'device.json']},limits=['Ranges of four-pair medians across two rates, two callbacks and two host scopes, not confidence intervals.','Standalone actual MPC process, not in-app scheduling/listening.','Fixed4x reference is current limiter-only topology. All raw timing pairs retained.'])
write_json(A/'AUDIT.json',report);print(json.dumps({k:report[k]for k in ['counts','by_case','descriptive_only_4_vs_8','cleanup']},indent=2))
