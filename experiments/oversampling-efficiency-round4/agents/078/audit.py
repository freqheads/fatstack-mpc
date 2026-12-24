"""Concrete retained-record audit; does not load plugins or start clocks."""
import json,hashlib,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
sources=[
 'experiments/oversampling-efficiency-round4/coordinator/results/second-historical/cpu.json',
 'experiments/oversampling-efficiency-round4/coordinator/results/second-process-call/cpu.json',
 'experiments/oversampling-efficiency-round4/coordinator/TIMING.md',
 'experiments/oversampling-efficiency-round4/coordinator/interim-plan.json',
 'experiments/oversampling-efficiency-round4/coordinator/cpu.py',
 'experiments/oversampling-efficiency-round4/coordinator/process_call_host.cpp',
 'experiments/adaptive-oversampling/host.cpp',
 'experiments/stable-oversampling/auto_host.cpp',
 '/private/tmp/fatstack-r4-001/src/Fatstack.cpp',
 '/private/tmp/fatstack-r4-001/src/LimiterIsland.h',
 '/private/tmp/fatstack-1.3.0/Fatstack/src/Fatstack.cpp']
hashes={s:hashlib.sha256((ROOT/s).read_bytes()).hexdigest() for s in sources}
rows=[];negative=[];coverage={};maxerr=0
for scope,rel in zip(['historical','prepacked'],sources[:2]):
 x=json.loads((ROOT/rel).read_text());coverage[scope]={'baselines':sorted(set(c['baseline'] for c in x['cases'])),'ceilings':sorted(set(c['ceiling'] for c in x['cases'])),'recorded_cases':len(x['cases']),'scope':x['cost_scope']}
 selected=[c for c in x['cases'] if c['candidate']=='parent' and c['workload'] in ['busy_transients','quiet_bass'] and c['block']==128 and c['ceiling'] in ['1x','2x','4x','8x']]
 for c in selected:
  ratios=[]
  for p in c['timing']['pairs']:
   r=p['reference'];a=p['candidate'];ratios.append((a['cpu_seconds']/a['iterations'])/(r['cpu_seconds']/r['iterations']))
  err=max(abs(a-b) for a,b in zip(ratios,c['cpu_ratios']));maxerr=max(maxerr,err)
  reduction=statistics.median([100*(1-r) for r in ratios]);reported=c['timing']['statistics']['cpu']['reduction_percent']['median'];assert abs(reduction-reported)<1e-10
  rows.append(dict(scope=scope,workload=c['workload'],ceiling=c['ceiling'],baseline=c['baseline'],raw_cpu_pairs=[{'reference':p['reference']['cpu_seconds'],'candidate':p['candidate']['cpu_seconds'],'reference_iterations':p['reference']['iterations'],'candidate_iterations':p['candidate']['iterations']} for p in c['timing']['pairs']],ratios=ratios,median_ratio=statistics.median(ratios),median_reduction_percent=reduction))
 sr=[r for r in rows if r['scope']==scope and r['ceiling']=='8x' and r['workload']=='quiet_bass']
 a=next(r for r in sr if r['baseline']=='8x'); b=next(r for r in sr if r['baseline']=='released1x')
 negative.append({'scope':scope,'workload':'quiet_bass','selected_ceiling':'8x','against_optimized_fixed8x_reduction_percent':a['median_reduction_percent'],'against_released1x_ratio':b['median_ratio'],'reject_fixed8x_saving_as_proof_of_near1x':a['median_reduction_percent']>0 and b['median_ratio']>1,'qualification':'Separate paired runs; do not divide these medians to invent an unmeasured baseline comparison.'})
result={'worker_id':'078','status':'complete_with_scope_gap','question':'Limiter-only versus released full-core topology accounting','method':'Read-only scalar recomputation and source-call-map audit; no new CPU clocks. Frozen task unchanged.','command':'python3 experiments/oversampling-efficiency-round4/agents/078/audit.py','hashes':hashes,'coverage':coverage,'recomputed_records':rows,'maximum_ratio_discrepancy':maxerr,'wrong_denominator_negative':negative,'source_call_map':[{'source':sources[8],'lines':'494-529','calls':'adaptiveGraph -> commonCore.process at base rate -> island observer/copy; legacy -> engines[activeMode].render; transitions may render prior engine too'},{'source':sources[9],'lines':'27-75,149-151,199-259','calls':'Path resamples limiter input and clips; delayed native fallback, gain and observer/history state retained. Optimized fixed disables controller, not full-core topology.'},{'source':sources[10],'lines':'87-91,118-154','calls':'released Engine prepares core at rate*factor; up FIR -> core.process at high rate -> down FIR'},{'source':sources[6],'lines':'55-71','calls':'Run.process deinterleaves and scans peak -> plugin processReplacing -> mode accounting; optional output interleave excluded when nullptr'},{'source':sources[5],'lines':'20-36','calls':'prepack before measurement; operation calls processReplacing plus cursor; benchmark measure_batch includes full plugin work'}],'failures_or_gaps':['Retained direct released product anchor is 1x only. Baselines 2x/4x/8x in audited matrix are optimized fixed limiter-only, NOT direct released full-core factor anchors. No direct released2x/4x/8x CPU conclusion available from these records.','Historical minus prepacked is not valid packing-overhead subtraction: memory/address/cache workloads differ.','Source-stage files are temporary and may be removed; hashes retained.','CPU savings alone do not establish fidelity over1x; no MPC execution or machine-wide exclusivity established.'],'jobs_running':False}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'records':len(rows),'max_ratio_discrepancy':maxerr,'negative':negative,'coverage':coverage},indent=2))
