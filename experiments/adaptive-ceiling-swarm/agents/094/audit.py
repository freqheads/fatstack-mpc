"""Bounded scoring-policy audit; no renders, timings, or production mutations."""
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import numpy as np
from dsp_lab import waveform, hosts, metrics
from dsp_lab.provenance import sha256, write_json
ROOT=Path(__file__).resolve().parents[4]
A=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('study094',ROOT/'experiments/adaptive-oversampling/run_study.py')
study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)
N=2053
ref=np.full((N,2),.05,dtype=np.float32)
rows=[]
for position in (0,1024,N-1):
 for channel in (0,1,'antiphase'):
  out=ref.copy()
  if channel=='antiphase':out[position]+=[.125,-.125]
  else:out[position,channel]+=.125
  m=study.score(ref,out,48000)
  assert m['original_frames']==N and m['compared_frames']==N and m['candidate_offset_frames']==0
  assert m['unequal_float_words']==(2 if channel=='antiphase' else 1)
  assert not m['screen_pass'] and abs(m['residual_peak_dbfs']-metrics.db(.125))<1e-5
  rows.append({'frame':position,'channel':channel,'float_words':m['float_words'],'unequal_float_words':m['unequal_float_words'],'peak_dbfs':m['residual_peak_dbfs'],'worst_10ms_dbfs':m['worst_10ms_residual_rms_dbfs'],'screen_pass':m['screen_pass']})
invalid=[]
for name,out in [('short',ref[:-1]),('mono',ref[:,:1]),('nan',ref.copy()),('inf',ref.copy())]:
 if name in ('nan','inf'):out[-1,1]=float(name)
 try:study.score(ref,out,48000)
 except ValueError as e:invalid.append({'case':name,'exception':type(e).__name__,'message':str(e)})
 else:raise AssertionError(name)
records=[]
for path in sorted((ROOT/'experiments/adaptive-ceiling-swarm/coordinator/results').glob('*quality.json')):
 data=json.loads(path.read_text());cases=data.get('cases',[]);counts={};problems=[];failures=0;all_screens=[]
 for i,c in enumerate(cases):
  key=(c.get('workload'),c.get('block'),c.get('candidate'));counts[key]=counts.get(key,0)+1
  def walk(v):
   if isinstance(v,dict):
    if 'screen_pass' in v:all_screens.append(v['screen_pass'])
    if 'compared_frames' in v:
     pass
     if v['compared_frames']!=v['original_frames'] or v.get('candidate_offset_frames')!=0:problems.append(i)
    for x in v.values():walk(x)
   elif isinstance(v,list):
    for x in v:walk(x)
  walk(c)
  failures+=int(not c.get('versus_fixed8',{}).get('screen_pass',True))
 candidates=sorted({c.get('candidate') for c in cases if c.get('candidate') is not None})
 expected={(w,b,c) for w in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake') for b in (128,511) for c in candidates}
 records.append({'path':str(path.relative_to(ROOT)),'sha256':sha256(path),'cases':len(cases),'candidate_names':candidates,'missing_expected_default_grid':sorted([list(x) for x in expected-set(counts)]),'duplicates':sum(n-1 for n in counts.values()),'nonwhole_or_offset_records':len(problems),'retained_versus_fixed8_screen_failures':failures,'all_nested_screen_count':len(all_screens),'all_nested_screen_failures':sum(not v for v in all_screens)})
paths=[Path(__file__),Path(study.__file__),Path(waveform.__file__),Path(metrics.__file__),Path(hosts.__file__),ROOT/'experiments/adaptive-ceiling-swarm/coordinator/compare_candidates.py',ROOT/'experiments/stable-oversampling/auto_quality.py']
result={'worker_id':'094','question':'Verify no sample, transient, channel or failure exclusions in current quality scoring','kind':'audit','status':'implemented_and_tested','method':'Actual installed DSP Lab plus existing study.score; first/middle/final impulse perturbations in each stereo channel and antiphase; malformed outputs; scalar retained-report inventory. Static root persistence audit. No timing/render.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],'source_hashes':{str(p):sha256(p) for p in paths},'binary_hashes':{},'scalar_results':{'frames':N,'perturbation_cases':rows,'invalid_output_rejections':invalid,'report_inventory':records},'conclusions':['All9 single-frame perturbations fail unchanged screens, including final partial10ms window and opposite-polarity channels. Whole stereo Float words counted; startup and final sample retained.','NaN/Inf/short/mono reject with ValueError; renderer source validates exact byte count and finite samples and propagates nonzero subprocess exits.','Primary residual/peak/worst-window gates include every frame. Secondary DSP Lab Hann spectral windows exclude incomplete final FFT window; envelope_rmse excludes incomplete final10ms block. These diagnostics are not screen gates.','Root compare_candidates quality writes only after all renders: an exception aborts without a structured failed-case record or partial current-run quality.json; old output may survive. Retained numeric screen failures are not dropped. Completeness cannot be certified for aborted/unrecorded runs.'],'limits':['Not universal exclusion-free certification: secondary windows omit suffix samples by design, and root failure persistence is incomplete.','Inventory default-grid expectation uses observed candidate names; cannot detect a requested candidate missing from every record or unspecified nondefault CLI block list.','No audio binaries rerendered; report hashes verify inspected scalar artifacts, not original raw samples. Source and installed DSP Lab may differ; installed paths/hashes are authoritative for executed tests.','No CPU, hardware, listening, fidelity improvement or performance claim.']}
write_json(A/'result.json',result)
print(json.dumps({'perturbations':len(rows),'invalid_rejections':len(invalid),'inventories':records},indent=2))
