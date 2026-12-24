import json,hashlib,pathlib
B=pathlib.Path(__file__).resolve().parents[2]; R=B.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
reports={n:json.loads((B/'agents'/n/'result.json').read_text()) for n in ['001','005','006','007','011','013']}
checks=[]
def check(path,expected,origin):
 p=pathlib.Path(path)
 if not p.is_absolute():p=R/p
 if not p.exists():checks.append(dict(path=str(p),origin=origin,status='missing'));return
 actual=sha(p);checks.append(dict(path=str(p),origin=origin,expected=expected,actual=actual,match=expected==actual))
for n,d in reports.items():
 for k in ['source_hashes','binary_hashes']:
  for p,h in d.get(k,{}).items():
   if isinstance(h,str) and len(h)==64:
    if n=='006' and p in ['recipe','LimiterIsland.h','isolated_probe_source','isolated_staged_LimiterIsland.h']:
     checks.append(dict(origin=n,label=p,expected=h,status='source_alias_not_resolved'));continue
    check(p,h,n)
 for group in ['binaries','builds']:
  for k,v in d.get(group,{}).items():
   if isinstance(v,dict) and 'path' in v and 'sha256' in v:check(v['path'],v['sha256'],n)
 for k,v in d.get('builds',{}).items():
  if 'binary_sha256' in v:check('/private/tmp/fatstack-swarm-'+n+'/'+k+'.dylib',v['binary_sha256'],n)
root=B/'coordinator/results/candidate-quality.json';q=json.loads(root.read_text())
for k,v in q['binaries'].items():check(v['path'],v['sha256'],'root_quality')
rows=[]
for c in q['cases']:
 one=c['fixed_versus_reference128']['1x']['residual_rms_dbfs'];a=c['versus_reference128'];conv=c['reference_convergence64_to128']
 rows.append(dict(workload=c['workload'],candidate=c['candidate'],block=c['block'],reference_converged=conv['screen_pass'],improvement_over1x_db=one-a['residual_rms_dbfs'],candidate_vs_fixed8_pass=c['versus_fixed8']['screen_pass'],candidate_vs128_pass=a['screen_pass']))
r13=[dict(probe=c['probe'],block=c['block'],reference_pass=c['versus128']['64']['screen_pass'],reference_peak=c['versus128']['64']['residual_peak_dbfs'],improvement8_over1_db=c['rms_error_reduction_8x_over1x_db'],eight_pass=c['versus128']['8']['screen_pass']) for c in reports['013']['results']]
out=dict(worker_id='096',question='Reference/model limitations: what improvement-over1x is and is not demonstrated',kind='audit',status='measured',method='Independent scalar recomputation from retained complete-record reports plus current-file SHA256 verification; no new renders or timings.',commands=['python3 experiments/adaptive-ceiling-swarm/agents/096/audit.py'],source_hashes={str(p.relative_to(R)):sha(p) for p in [B/'agents'/n/'result.json' for n in reports]+[root,pathlib.Path(__file__).resolve()]},provenance_checks=checks,scalar_results=dict(root_quality_cases=rows,worker013=r13,worker006=reports['006']['summary'],worker011=reports['011']['conclusions']['improvement_range_db'],independent_clip_diagnostic=reports['005']['independent_coherent_diagnostic']['factors']),conclusions=['Improvement-over1x is demonstrated as lower unfitted complete-record residual to a same-topology128x limiter reference on finite synthetic cohorts, plus reduced nonfundamental energy in the independent memoryless-clip analytic diagnostic.','Worker013 demonstrates8x improvement on two converged demanding records despite8x failing strict128x screens; burst reference fails convergence and cannot be promoted.','Quiet linear improvements can chiefly measure FIR response differences, not nonlinear alias removal.006 measures64x attenuation24.13dB at23039Hz and36.38dB at23812Hz.','007 identifies upstream compressor fold products shared by all limiter-only references; final clipping changes these products, so preclip fold amplitude is not an additive final error floor.','Neither same-filter convergence nor Auto/fixed8 equivalence proves ideal full-plugin fidelity, improved subjective character, or total CPU near1x.'],limits=['Audit of existing scalars/hashes, not independent rerender/listening/CPU/device execution.','No filename containing rootv2 quality exists under experiments; audited current coordinator candidate-quality.json and inspected fused-cached-callback-quality.json instead.','Same finite-support FIR family, base-rate upstream processing, finite synthetic cohorts; no approved perceptual thresholds.','SHA256 verifies current provenance bytes, not correctness of the reference model.'])
(B/'agents/096/result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(checks=len(checks),mismatches=[x for x in checks if x.get('match') is False],missing=[x for x in checks if x.get('status')=='missing'],root_cases=len(rows),root_converged=sum(x['reference_converged'] for x in rows),root_improvement_range=[min(x['improvement_over1x_db'] for x in rows),max(x['improvement_over1x_db'] for x in rows)],worker013=r13),indent=2))
