#!/usr/bin/env python3
"""Frozen v0.2.5 derivative regression, preserving all prior reports.

No fitting or source changes. Every raw regression is counted, including changes
bounded by one float ULP relative to the selected parent prototype.
"""
import hashlib,json,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.io import wavfile
import validate_idle_gate_regression_v5 as v
ROOT=v.ROOT
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle-gate-corrected-regression'
CANDIDATE=ROOT/'measurements/refinement-v5-2026-12-15/idle/candidate/Fatstack-v025.cpp'
CANDIDATE_SHA='6fd286c1f4768fdfc87805a5164559564360b8c59b7d6a594540f39715e1b1ee'
SOURCES={'baseline':v.SOURCES['baseline'],'parent_keep':v.SOURCES['keep'],'candidate_v025':CANDIDATE}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,x):path.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')

def ordered_float(x):
 bits=x.view(np.uint32).astype(np.int64);magnitude=bits&0x7fffffff
 return np.where((bits&0x80000000)!=0,0x80000000-magnitude,0x80000000+magnitude)

def change(a,b):
 d=a.astype(float)-b.astype(float);ulp=np.abs(ordered_float(a)-ordered_float(b));maximum=int(np.max(ulp))
 return {'max_abs_change':float(np.max(abs(d))),'max_ulp_distance':maximum,
  'changed_samples':int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32))),
  'all_changes_at_most_one_ulp':maximum<=1}

def run_one(api,record):
 rate,x=wavfile.read(record['input']);rr,y=wavfile.read(record['reference']);assert rate==rr==record['rate']
 z=v.render_audio(api,x,rate,record['block'],record['parameters'],record['events'])
 if not np.isfinite(z).all():raise ValueError('Nonfinite derivative output')
 return {**v.describe(record),'silence':bool(not np.any(x)),'metrics':v.metrics(z,y),
  'native_audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()},z

def summarize(rows,base):
 summaries=[]
 for cohort in ['all','matrix','reused108']:
  for rate in [None,44100,48000,96000]:
   for kind in ['audio','silence','all']:
    rr=[r for r in rows if (cohort=='all' or r['cohort']==cohort) and (rate is None or r['rate']==rate) and (kind=='all' or r['silence']==(kind=='silence'))]
    if not rr:continue
    pairs=[(r,base[v.key(r)]) for r in rr];a=[b['metrics'] for _,b in pairs];b=[r['metrics'] for r in rr]
    def m(items):return {'passes':sum(x['passes_1e_minus6'] for x in items),'mean_rmse':float(np.mean([x['rmse'] for x in items])),
     'max_abs_error':max(x['max_abs_error'] for x in items),'median_relative_rms_db':float(np.median([x['relative_rms_db'] for x in items]))}
    summaries.append({'cohort':cohort,'rate':rate,'kind':kind,'cases':len(rr),'baseline':m(a),'candidate':m(b),
     'rms_improved':sum(r['metrics']['rmse']<o['metrics']['rmse'] for r,o in pairs),'rms_regressed':sum(r['metrics']['rmse']>o['metrics']['rmse'] for r,o in pairs),
     'max_improved':sum(r['metrics']['max_abs_error']<o['metrics']['max_abs_error'] for r,o in pairs),'max_regressed':sum(r['metrics']['max_abs_error']>o['metrics']['max_abs_error'] for r,o in pairs),
     'either_metric_regressed':sum(r['metrics']['rmse']>o['metrics']['rmse'] or r['metrics']['max_abs_error']>o['metrics']['max_abs_error'] for r,o in pairs),
     'records_at_most_one_ulp_from_parent':sum(r['change_vs_parent_keep']['all_changes_at_most_one_ulp'] for r in rr),
     'max_change_vs_parent_keep':max(r['change_vs_parent_keep']['max_abs_change'] for r in rr)})
 return summaries

def main():
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir(parents=True);assert sha(CANDIDATE)==CANDIDATE_SHA;assert sha(SOURCES['baseline'])==v.EXPECTED
 data=v.records();before={'sources':{k:sha(p) for k,p in SOURCES.items()},'production':sha(ROOT/'plugins/Fatstack/src/Fatstack.cpp'),
  'header':sha(ROOT/'plugins/Fatstack/src/FastApproxMath.h'),'bridge':hashlib.sha256(v.BRIDGE.encode()).hexdigest(),
  'bridge_script':sha(Path(v.__file__)),'script':sha(Path(__file__)),
  'derivation':sha(CANDIDATE.parent/'DERIVATION.json'),
  'records':[{**v.describe(r),'input_sha256':sha(r['input']),'reference_sha256':sha(r['reference']),'frozen_sha256':sha(r['frozen']),'manifest_sha256':sha(r['manifest'])} for r in data]}
 dump(OUT/'frozen-before.json',before)
 with tempfile.TemporaryDirectory(prefix='idle-corrected-v5-') as td:
  apis=v.compile_models(SOURCES,td)
  def baseline_one(record):
   row,z=run_one(apis['baseline'],record);rate,built=wavfile.read(record['frozen']);assert rate==record['rate']
   row['frozen_audio_sha256']=hashlib.sha256(built.tobytes()).hexdigest();row['bitwise_equal']=row['frozen_audio_sha256']==row['native_audio_sha256'];row['native_vs_frozen_max']=float(np.max(abs(z.astype(float)-built.astype(float))));return row
  with ThreadPoolExecutor(max_workers=2) as pool:baseline_rows=list(pool.map(baseline_one,data))
  baseline={v.key(r):r for r in baseline_rows};proof={'cases':len(baseline_rows),'all_audio_bits_equal':all(r['bitwise_equal'] for r in baseline_rows),'max_difference':max(r['native_vs_frozen_max'] for r in baseline_rows),'rows':baseline_rows};dump(OUT/'baseline-equivalence.json',proof)
  if not proof['all_audio_bits_equal']:raise RuntimeError('Native baseline does not match frozen VST audio bits')
  print('BASELINE_BITWISE_VERIFIED',len(data),flush=True)
  def candidate_one(record):
   row,z=run_one(apis['candidate_v025'],record);_,old=wavfile.read(record['frozen']);parent_row,parent=run_one(apis['parent_keep'],record)
   row['change_vs_baseline']=change(z,old);row['change_vs_parent_keep']=change(z,parent);row['parent_keep_metrics']=parent_row['metrics'];return row
  with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(candidate_one,data))
 summaries=summarize(rows,baseline);regressions=[]
 for row in rows:
  old=baseline[v.key(row)];rms=row['metrics']['rmse']>old['metrics']['rmse'];maximum=row['metrics']['max_abs_error']>old['metrics']['max_abs_error']
  if rms or maximum:regressions.append({**v.describe(row),'rms_regressed':rms,'max_regressed':maximum,'baseline':old['metrics'],'candidate':row['metrics'],
   'change_vs_baseline':row['change_vs_baseline'],'change_vs_parent_keep':row['change_vs_parent_keep']})
 after={'sources':{k:sha(p) for k,p in SOURCES.items()},'production':sha(ROOT/'plugins/Fatstack/src/Fatstack.cpp'),'header':sha(ROOT/'plugins/Fatstack/src/FastApproxMath.h'),
  'bridge':hashlib.sha256(v.BRIDGE.encode()).hexdigest(),'bridge_script':sha(Path(v.__file__)),'script':sha(Path(__file__)),'derivation':sha(CANDIDATE.parent/'DERIVATION.json')}
 if any(after[k]!=before[k] for k in after):raise RuntimeError('Frozen model/source/helper changed')
 dump(OUT/'frozen-after.json',after)
 report={'scope':'Frozen private derivative; complete raw samples; no alignment/trimming/level fitting. Every regression counted even if bounded by one ULP.',
  'candidate_source_sha256':CANDIDATE_SHA,'tolerance':1e-6,'baseline_bitwise_cases':len(data),'summaries':summaries,'regressions':regressions,'rows':rows,
  'interpretation':'Parent keep differs only by strict public -100dB activity threshold, exact nominalOutput unity anchor, and removed unusedbranch/version metadata; one-ULP labels describe output changes and do not exempt failures.'}
 dump(OUT/'results.json',report)
 lines=['# Corrected frozen idle-gate derivative regression','',report['scope'],'',f'Candidate source SHA256: `{CANDIDATE_SHA}`. Baseline audio matches the actual frozen0.2.4 VST bitwise on all616 recordings.','',
  '| Cohort | Rate | Kind | Cases | Pass before/after | Mean RMS before | Mean RMS after | Max before | Max after | RMS improved/regressed | Max improved/regressed |',
  '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 for s in summaries:
  if s['kind']=='all':continue
  a,b=s['baseline'],s['candidate'];lines.append(f"| {s['cohort']} | {s['rate'] or 'all'} | {s['kind']} | {s['cases']} | {a['passes']}/{b['passes']} | {a['mean_rmse']:.9g} | {b['mean_rmse']:.9g} | {a['max_abs_error']:.9g} | {b['max_abs_error']:.9g} | {s['rms_improved']}/{s['rms_regressed']} | {s['max_improved']}/{s['max_regressed']} |")
 lines+=['','All strict RMS/max regressions, including one-ULP changes from the Output anchor, are listed in results.json. ULP labels compare the new derivative with the selected original keep prototype; no regression is suppressed. This reused regression cohort is not independent fresh validation. No source or model changes followed these results.']
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n')
 print(json.dumps([s for s in summaries if s['rate'] is None and s['kind']!='all'],indent=2),flush=True)
 print('STRICT_REGRESSION_RECORDS',len(regressions),'ONE_ULP_BOUNDED_VS_PARENT',sum(r['change_vs_parent_keep']['all_changes_at_most_one_ulp'] for r in regressions),flush=True)

if __name__=='__main__':main()
