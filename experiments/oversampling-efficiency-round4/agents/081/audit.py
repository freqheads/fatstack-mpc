"""Fatstack archived holdout census; no rendering or reconstruction."""
from pathlib import Path
import gzip,json,hashlib,collections
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent; R=H.parents[3]
B=R/'experiments/oversampling-fidelity-round3'; A=B/'agents/097'
def load(p): return json.loads(Path(p).read_text())
old=load(A/'result.json'); receipt=load(B/'coordinator/results/scalar-archives.json')
inputs=[A/n for n in ['result.json','LOCK.json','HOST-LOCK.json','EXECUTION.json','derived-output-inventory.json','host.cpp','run.py','failures.json']]+[B/'coordinator/results'/n for n in ['scalar-archives.json','derived-audio-cleanup.json']]+[R/'experiments/oversampling-efficiency-round4/agents'/i/n for i in ['063','064'] for n in ['result.json','README.md']]
inputs += [R/e['archive'] for e in receipt['entries'] if '/holdout-' in e['archive']]
locked={str(p):sha256(p) for p in inputs}
write_json(H/'LOCK.json',{'scope':'Pre-audit hashes; historical original locks unchanged','files':locked})
archives=[]; data={}
for e in receipt['entries']:
 if '/holdout-' not in e['archive']:continue
 p=R/e['archive']; raw=gzip.decompress(p.read_bytes());x=json.loads(raw) if p.name.endswith('.json.gz') else [json.loads(line) for line in raw.splitlines()]
 assert sha256(p)==e['archive_sha256'];assert hashlib.sha256(raw).hexdigest()==e['source_sha256']==e['decompressed_sha256']; assert len(x)==e['scalar_records']
 archives.append(dict(path=e['archive'],records=len(x),archive_sha256=sha256(p),decompressed_sha256=hashlib.sha256(raw).hexdigest(),receipt_match=True));data[p.name]=x
manifest=data['holdout-output-manifest.json.gz'];commands=data['holdout-commands.jsonl.gz'];metrics=data['holdout-metrics.jsonl.gz']
assert len(manifest)==len(commands)==11640 and len(metrics)==17280
assert len({r['id'] for r in manifest})==11640 and {r['id'] for r in commands}=={r['id'] for r in manifest}
assert all(set(['id','path','sha256','shape','dtype','trace_path','trace_sha256'])<=r.keys() and r['shape'][1]==2 and r['dtype']=='<f4' for r in manifest)
assert all(set(['case','candidate','callback_frames','factor','comparison','metrics'])<=r.keys() and r['metrics']['original_frames']==r['metrics']['compared_frames'] and r['metrics']['candidate_offset_frames']==0 and r['metrics']['normalization']=='none' for r in metrics)
comparison={}
for k in sorted({r['comparison'] for r in metrics}):
 rows=[r for r in metrics if r['comparison']==k]; comparison[k]=dict(records=len(rows),screen_passes=sum(r['metrics']['screen_pass'] for r in rows),word_exact=sum(r['metrics']['unequal_float_words']==0 for r in rows))
fail=[r for r in metrics if r['comparison']=='adaptive_vs_kernel_matched_fixed' and not r['metrics']['screen_pass']]
assert len(fail)==60 and {r['case'] for r in fail}=={'8000-color_controls'}
groups=[]
for c in sorted({r['candidate'] for r in fail}):
 rows=[r for r in fail if r['candidate']==c]; assert len(rows)==12
 assert {(r['factor'],r['callback_frames'])for r in rows}=={(f,b)for f in [2,4,8]for b in [1,37,128,511]}
 groups.append(dict(candidate=c,records=len(rows),worst_rms_dbfs=max(r['metrics']['residual_rms_dbfs'] for r in rows),worst_peak_dbfs=max(r['metrics']['residual_peak_dbfs'] for r in rows)))
assert {r['candidate'] for r in fail}=={'permit045','balanced','balanced_contiguous','post_balanced','post_contiguous'}
for k in ['default1x_vs_released1x','adaptive1x_vs_released1x']: assert comparison[k]==dict(records=960,screen_passes=960,word_exact=960)
# Independent check from archived output identities, without the now-deleted samples.
byid={r['id']:r for r in manifest}; hash_identity=collections.Counter()
for r in manifest:
 case,mode,block,factor=r['id'].split('__')
 if factor=='f0' and mode.endswith(('-default','-adaptive')):
  assert r['sha256']==byid[f'{case}__released__{block}__f0']['sha256'];hash_identity[mode.rsplit('-',1)[1]]+=1
assert dict(hash_identity)=={'default':960,'adaptive':960}
inv=load(A/'derived-output-inventory.json'); assert len(inv['outputs'])==inv['count']==11641
assert sum(r['bytes'] for r in inv['outputs'])==inv['total_bytes']==10842057600
invmap={r['path']:r for r in inv['outputs']}; assert all(invmap[r['path']]['sha256']==r['sha256'] and invmap[r['path']]['bytes']==r['shape'][0]*8 for r in manifest)
available=[r['path']for r in inv['outputs']if Path(r['path']).exists()]
closure=[]
for name,key in [('LOCK.json','file_sha256'),('HOST-LOCK.json','files')]:
 paths=load(A/name)[key]; missing=[];mismatch=[]
 for p,h in paths.items():
  if not Path(p).is_file():missing.append(p)
  elif sha256(p)!=h:mismatch.append(p)
 closure.append(dict(lock=name,total=len(paths),missing=missing,mismatched=mismatch,matching=len(paths)-len(missing)-len(mismatch)))
# Deliberately fake counts must be rejected by the same exact census assertion.
negative=[]
for bad in [11639,11641]:
 try: assert len(manifest)==bad
 except AssertionError:negative.append(dict(fake_render_count=bad,rejected=True))
assert len(negative)==2
assert all(sha256(p)==h for p,h in locked.items())
write_json(H/'failures.json',fail)
r63=load(R/'experiments/oversampling-efficiency-round4/agents/063/result.json');r64=load(R/'experiments/oversampling-efficiency-round4/agents/064/result.json')
result=dict(worker='081',status='complete_archived_census_with_known_failures',fresh_trials=0,rendered_records=len(manifest),comparison_rows=len(metrics),render_commands=len(commands),archives=archives,comparison_census=comparison,matched_fixed_failures=groups,one_x_archived_output_hash_identity=dict(hash_identity),deleted_arrays=dict(inventoried=inv['count'],logical_bytes=inv['total_bytes'],currently_available=len(available),available_paths=available),historical_lock_current_availability=closure,negative_count_tests=negative,current_regressions=dict(worker063_summary=r63['summary'],worker064_conclusion=r64['conclusion'],worker064_derivative=r64['diagnostic_derivative']),original_evidence_unchanged=True,commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/081/audit.py'],hashes=dict(audit=sha256(__file__),lock=sha256(H/'LOCK.json'),failures=sha256(H/'failures.json')),limits=['Scalar and hash audit only; no freshly captured samples, builds, clocks or corpus.','Deleted arrays cannot be re-scored or independently rehashed now; historical output hashes are retained identities.','Original source/binary closure gaps remain; current hash matches do not prove historic compiler reproduction.','Current063/064 reuse existing regression fixtures, not prospective fresh holdouts.','No CPU, subjective quality, fidelity-over1x, MPC/ARM or promotion claim.'],no_jobs_remaining=True)
write_json(H/'result.json',result)
print(json.dumps({k:result[k]for k in ['status','rendered_records','comparison_rows','matched_fixed_failures','one_x_archived_output_hash_identity','deleted_arrays','historical_lock_current_availability','negative_count_tests']},indent=2))
