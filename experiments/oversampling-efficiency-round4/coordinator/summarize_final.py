"""Human-scale Fatstack campaign summary from retained DSP Lab timing statistics."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import json
HERE=Path(__file__).resolve().parent;RESULTS=HERE/'results'
rows=[];quality=[];files=[]
for path in sorted(RESULTS.glob('final-cpu-*/cpu.json')):
 data=json.loads(path.read_text());assert data['status']=='complete';scope='process-call'if'process-call'in path.parent.name else'historical';files.append({'path':str(path.relative_to(HERE.parent)),'sha256':sha256(path),'cases':len(data['cases'])})
 for r in data['cases']:
  s=r['timing']['statistics']['cpu']['reduction_percent'];rows.append({k:r[k]for k in ['candidate','workload','block','ceiling','baseline']}|{'scope':scope,'paired_median_ratio':1-s['median']/100,'paired_minimum_ratio':1-s['maximum']/100,'paired_maximum_ratio':1-s['minimum']/100,'pair_count':r['timing']['pair_count'],'raw_ratios':r['cpu_ratios']})
 q=json.loads((path.parent/'quality.json').read_text());assert q['status']=='complete';quality+=q['cases']
assert len(rows)==600 and sum(r['pair_count']for r in rows)==2400
fresh=json.loads((RESULTS/'fresh-holdout.json').read_text());package=json.loads((RESULTS/'noise-package.json').read_text())
summary={'decision':{'campaign':'Completed measurements; coordinator acceptance is a separate record.','cpu_goal':'not_met','production_promotion':'none','production_defaults_changed':False,'main_previous_round':'180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9'},'fresh':fresh['summary'],'cpu':{'files':files,'comparisons':600,'pairs':2400,'table_units':'Ratio of paired median CPU to actual released1x. Ranges below span128/511callback medians, not confidence intervals.','cases':rows},'cpu_cold_quality':{'cases':len(quality),'screen_pass':sum(r['metrics']['screen_pass']for r in quality)},'package':{'records':package['summary']['records'],'exact':package['summary']['exact'],'header_closure':package['package_closure'],'shared_suite':'122run,116passed,6skipped; authoritative output retained in noise-package.json'},'limits':['NativeMac, no MPC CPU/listening claim.','Selected-ceiling consistency is distinct from fidelity over1x; full-chain oracle remains unqualified.','384screens per finalist are not384word-exact or an audibility percentage.','Same actual release anchors are reused across policies; normalized48/96k inputs may share bytes.','Two timing scopes differ in input memory/cache footprint; no overhead subtraction.','Fixed references are limiter-only current topology, not released full-core oversampling factors.','Source/configure/state semantic limits and provenance mistakes remain in original reports.']}
write_json(RESULTS/'final-summary.json',summary)
names={'quiet_bass':'Quiet bass','busy_transients':'Driven transients','quiet_to_hot':'Quiet to hot','silence_wake':'Silence and wake','mono_hot':'Mono driven'}
lines=['The following ranges span the paired medians at 128/511-frame callbacks. Each case uses four alternating pairs. A ratio of 1.00 is actual released 1× CPU; these are native Mac measurements.','', '| Input | Long hold, 8× ceiling | Support hold, 8× ceiling |','| --- | ---: | ---: |']
for workload,label in names.items():
 values=[]
 for candidate in ['long','support']:
  rs=[r['paired_median_ratio']for r in rows if r['scope']=='historical'and r['workload']==workload and r['candidate']==candidate and r['ceiling']=='8x'and r['baseline']=='released1x'];assert len(rs)==2;values.append(f'{min(rs):.2f}–{max(rs):.2f}×')
 lines.append('| '+label+' | '+' | '.join(values)+' |')
lines += ['', 'The narrower prepacked-call measurements agree on the main limitation: support-hold driven 8× costs 1.97–1.99× released 1×; quiet bass costs 1.78–1.88×. They are a separate clock boundary with different input/cache context, not an overhead subtraction.','']
(HERE/'CPU_TABLE.md').write_text('\n'.join(lines))
print(summary['cpu_cold_quality']);print('\n'.join(lines))
