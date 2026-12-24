"""Independent retained-record arithmetic review for round-four CPU records only."""
from pathlib import Path
import json,statistics,hashlib,datetime,math
study=Path(__file__).resolve().parents[2];receipts=[];errors=[]
for path in sorted((study/'coordinator/results').rglob('cpu.json')):
 data=json.loads(path.read_text());case_count=pair_count=0;max_error=0.;ratios=[]
 for case in data.get('cases',[]):
  timing=case['timing'];pairs=timing['pairs'];case_count+=1;pair_count+=len(pairs)
  assert timing['pair_count']==len(pairs)
  values={'wall':[],'cpu':[]}
  for pair in pairs:
   for clock in values:
    r=pair['reference'];c=pair['candidate'];rv=r[clock+'_seconds']/r['iterations'];cv=c[clock+'_seconds']/c['iterations']
    expected={'reference_seconds_per_iteration':rv,'candidate_seconds_per_iteration':cv,'speedup':rv/cv,'reduction_percent':100*(1-cv/rv)}
    for k,v in expected.items():
     observed=pair['derived'][clock][k];delta=abs(v-observed);max_error=max(max_error,delta)
     if not math.isclose(v,observed,rel_tol=1e-12,abs_tol=1e-12):errors.append([str(path),case_count,pair['pair_index'],clock,k,v,observed])
    values[clock].append(expected)
  for clock,vs in values.items():
   for k in vs[0]:
    median=statistics.median(v[k] for v in vs);observed=timing['statistics'][clock][k]['median'];max_error=max(max_error,abs(median-observed))
    if not math.isclose(median,observed,rel_tol=1e-12,abs_tol=1e-12):errors.append([str(path),case_count,clock,k,'median',median,observed])
  ratios.append(dict(candidate=case['candidate'],workload=case['workload'],ceiling=case['ceiling'],baseline=case['baseline'],cpu_candidate_over_reference=statistics.median(v['candidate_seconds_per_iteration']/v['reference_seconds_per_iteration'] for v in values['cpu'])))
 receipts.append(dict(path=str(path.relative_to(study)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),cases=case_count,pairs=pair_count,max_arithmetic_error=max_error,cost_scope=data.get('cost_scope'),ratios=ratios))
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Independent arithmetic audit of retained records, no timing execution',files=receipts,errors=errors,pass_all=not errors)
Path(__file__).with_name('timing-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(files=len(receipts),cases=sum(x['cases'] for x in receipts),pairs=sum(x['pairs'] for x in receipts),errors=len(errors))))
