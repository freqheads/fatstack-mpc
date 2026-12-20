#!/usr/bin/env python3
"""Actual frozen VST3 verification of locked v5 main and odd-block outputs.

Preserves all native files. Requires exact audio-byte SHA256 agreement with the
locked native outputs before publishing reference metrics. No fitting/adjustment.
"""
import argparse,hashlib,json,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parents[1]
V5=ROOT/'measurements/refinement-v5-2026-12-15'
FRESH=V5/'idle/unseen-seed2026121525'
ODD=V5/'idle/odd-block-validation'
OUT=V5/'actual-vst'
HOST_SOURCE=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
HOST=OUT/'frozen-host/FatstackRender'
SOURCES={'v024':'8de1be7ed587027b1a3bdaaaf58b375cc8b8641b9a28ba2f8c24ce0529b8c056',
         'v025':'6fd286c1f4768fdfc87805a5164559564360b8c59b7d6a594540f39715e1b1ee'}
PLUGINS={role:ROOT/f'dist/{version}/FATSTACK.vst3' for role,version in [('v024','0.2.4'),('v025','0.2.5')]}
BINARY_SHA={'v024':'9814c32e8eb61ca2e69b7257578425f0dc9f1a96b8a31be5520932fa6b43e4a6',
            'v025':'732684206d48ebe813ffb4038ef2d2bca128460fbcb8c9f85c3cd86ac3ad8536'}


def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def dump(path,x):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')


def expected_rows():
 rows=[];main=json.loads((FRESH/'native-results.json').read_text());odd=json.loads((ODD/'results.json').read_text())
 for r in main['rows']:
  rows.append({'cohort':'main','rate':r['rate'],'block':128,'case':r['case'],'probe':r['probe'],'silence':r['named_silence'],
   'reference':FRESH/f"reference-{r['rate']}"/r['case']/r['probe'],
   'native_hashes':{role:r[role]['audio_sha256'] for role in PLUGINS},'native_metrics':{role:r[role] for role in PLUGINS}})
 for r in odd['rows']:
  rows.append({'cohort':'odd','rate':48000,'block':r['block'],'case':r['case'],'probe':r['probe'],'silence':r['silence'],
   'reference':ODD/f"reference-b{r['block']}"/r['case']/r['probe'],
   'native_hashes':{role:r[role]['audio_sha256'] for role in PLUGINS},'native_metrics':{role:r[role] for role in PLUGINS}})
 assert len(rows)==102
 return rows


def actual_path(row,role):
 folder=FRESH/f"vst-{role}-{row['rate']}" if row['cohort']=='main' else ODD/f"vst-{role}-b{row['block']}"
 return folder/row['case']/row['probe']


def verify_locked_inputs():
 lock=json.loads((FRESH/'candidate-lock.json').read_text());prepared=json.loads((FRESH/'prepared.json').read_text())
 assert sha(FRESH/'prepared.json')==lock['prepared_sha256']
 for p,h in lock['source_hashes'].items():
  if p==str(HOST_SOURCE.relative_to(ROOT)):continue
  assert sha(ROOT/p)==h,p
 for r in prepared['files']:assert sha(FRESH/r['file'])==r['sha256'],r['file']
 for p,h in prepared['plans'].items():assert sha(FRESH/p)==h,p
 odd=json.loads((ODD/'LOCK.json').read_text());assert odd['candidate_sha256']==SOURCES['v025']
 for p,h in odd['files'].items():assert sha(ODD/p)==h,p
 return lock


def freeze_host():
 lock=verify_locked_inputs();wanted=lock['source_hashes'][str(HOST_SOURCE.relative_to(ROOT))]
 if not HOST.exists():
  if sha(HOST_SOURCE)!=wanted:raise RuntimeError('Host differs from the locked reference-render host')
  HOST.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(HOST_SOURCE,HOST)
 if sha(HOST)!=wanted:raise RuntimeError('Frozen host copy differs from locked host')
 return wanted


def invariants(role):
 plugin=PLUGINS[role];binary=plugin/'Contents/MacOS/FATSTACK';assert sha(binary)==BINARY_SHA[role]
 version='0.2.4' if role=='v024' else '0.2.5';manifest=ROOT/f'dist/{version}/SOURCE-SHA256.json';sources=json.loads(manifest.read_text());assert sources['plugins/Fatstack/src/Fatstack.cpp']==SOURCES[role]
 paths=[Path(__file__),HOST,FRESH/'candidate-lock.json',FRESH/'prepared.json',FRESH/'native-results.json',FRESH/'reference-hashes.json',ODD/'LOCK.json',ODD/'results.json',manifest]
 paths+=list(FRESH.glob('plan-*.json'))+list(FRESH.glob('input-*/*.wav'))+list(ODD.glob('plan-*.json'))+list((ODD/'input-48000').glob('*.wav'))
 paths += [r['reference'] for r in expected_rows()]
 for rate in [44100,48000,96000]:paths+=list((FRESH/f'native-{role}-{rate}').rglob('*.wav'))
 return {'candidate_source_sha256':SOURCES[role],'role':role,'files':{str(p):sha(p) for p in sorted(set(paths))},
  'plugin':{str(p.relative_to(plugin)):sha(p) for p in sorted(plugin.rglob('*')) if p.is_file()}}


def metrics(a,y):
 error=a.astype(float)-y.astype(float);maximum=float(np.max(abs(error)));rmse=float(np.sqrt(np.mean(error*error)));rms=float(np.sqrt(np.mean(y.astype(float)**2)));where=np.unravel_index(np.argmax(abs(error)),error.shape)
 return {'max_abs_error':maximum,'rmse':rmse,'relative_rms_db':float(20*np.log10(max(rmse,1e-20)/max(rms,1e-20))),
  'passes_1e_minus6':maximum<=1e-6,'samples_over_tolerance':int(np.count_nonzero(abs(error)>1e-6)),
  'worst_frame':int(where[0]),'worst_channel':int(where[1])}


def run_stage(role):
 OUT.mkdir(parents=True,exist_ok=True);proof_path=OUT/f'proof-{role}.json'
 if proof_path.exists():raise FileExistsError(proof_path)
 freeze_host();before=invariants(role);dump(OUT/f'frozen-before-{role}.json',before)
 jobs=[]
 for rate in [44100,48000,96000]:jobs.append(('main',rate,128,FRESH/f'input-{rate}',FRESH/f'plan-candidate-{rate}.json',FRESH/f'vst-{role}-{rate}'))
 for block in [63,65]:jobs.append(('odd',48000,block,ODD/'input-48000',ODD/'plan-candidate.json',ODD/f'vst-{role}-b{block}'))
 def render(job):
  cohort,rate,block,inputs,plan,destination=job
  if destination.exists():raise FileExistsError(destination)
  cmd=[str(HOST),'--plugin',str(PLUGINS[role]),'--input',str(inputs),'--output',str(destination),'--plan',str(plan),'--sample-rate',str(rate),'--block-size',str(block)]
  result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(OUT/f'render-{role}-{cohort}-{rate}-b{block}.log').write_text(result.stdout)
  if result.returncode:raise RuntimeError(result.stdout)
  return {'command':cmd,'exit_code':result.returncode}
 with ThreadPoolExecutor(max_workers=2) as pool:commands=list(pool.map(render,jobs))
 rows=[];all_match=True
 for row in expected_rows():
  path=actual_path(row,role);rate,a=wavfile.read(path);rr,y=wavfile.read(row['reference']);assert rate==rr==row['rate'] and a.shape==y.shape and a.dtype==np.float32 and np.isfinite(a).all()
  audio_hash=hashlib.sha256(a.tobytes()).hexdigest();matches=audio_hash==row['native_hashes'][role];all_match=all_match and matches
  if row['cohort']=='main':
   native=FRESH/f"native-{role}-{rate}"/row['case']/row['probe'];_,n=wavfile.read(native);assert hashlib.sha256(n.tobytes()).hexdigest()==row['native_hashes'][role]
  m=metrics(a,y);native_m=row['native_metrics'][role]
  rows.append({k:row[k] for k in ['cohort','rate','block','case','probe','silence']}|{'actual_wav_sha256':sha(path),'actual_audio_sha256':audio_hash,'native_audio_sha256':row['native_hashes'][role],
   'audio_bytes_match_native':matches,'metrics':m,'native_max_abs_error':native_m['max_abs_error'],'native_rmse':native_m['rmse'],
   'metrics_equal_native':m['max_abs_error']==native_m['max_abs_error'] and m['rmse']==native_m['rmse']})
 after=invariants(role);dump(OUT/f'frozen-after-{role}.json',after)
 if before!=after:raise RuntimeError('Frozen input/plan/source/plugin/host/native/reference changed during actual VST rendering')
 proof={'role':role,'source_sha256':SOURCES[role],'binary_sha256':BINARY_SHA[role],'cases':len(rows),'all_audio_bytes_match_native':all_match,
  'all_metrics_equal_native':all(r['metrics_equal_native'] for r in rows),'rows':rows,'commands':commands}
 dump(proof_path,proof)
 print(json.dumps({'role':role,'cases':len(rows),'all_audio_bytes_match_native':all_match,'all_metrics_equal_native':proof['all_metrics_equal_native'],
  'mismatches':[r for r in rows if not r['audio_bytes_match_native']]},indent=2),flush=True)
 if not all_match:raise RuntimeError('ACTUAL/NATIVE BYTE DISCREPANCY: stop before any accuracy conclusion')


def analyze():
 proofs={role:json.loads((OUT/f'proof-{role}.json').read_text()) for role in PLUGINS}
 if not all(p['all_audio_bytes_match_native'] for p in proofs.values()):raise RuntimeError('Native/actual mismatch blocks accuracy report')
 def key(r):return tuple(r[k] for k in ['cohort','rate','block','case','probe'])
 maps={role:{key(r):r for r in p['rows']} for role,p in proofs.items()};assert set(maps['v024'])==set(maps['v025']);rows=[]
 for k,a in maps['v024'].items():
  b=maps['v025'][k];x,y=a['metrics'],b['metrics'];rows.append({z:a[z] for z in ['cohort','rate','block','case','probe','silence']}|{'v024':x,'v025':y,
   'rms_improved':y['rmse']<x['rmse'],'rms_regressed':y['rmse']>x['rmse'],'max_improved':y['max_abs_error']<x['max_abs_error'],'max_regressed':y['max_abs_error']>x['max_abs_error'],
   'max_error_increase_fs':y['max_abs_error']-x['max_abs_error'],'max_error_increase_percent':100*(y['max_abs_error']/x['max_abs_error']-1) if x['max_abs_error'] else None,
   'v024_audio_sha256':a['actual_audio_sha256'],'v025_audio_sha256':b['actual_audio_sha256']})
 summary=[]
 for cohort in ['main','odd']:
  selectors=[(None,None)]+([(r,None) for r in [44100,48000,96000]] if cohort=='main' else [(48000,b) for b in [63,65]])
  for rate,block in selectors:
   for silence in [False,True]:
    rr=[r for r in rows if r['cohort']==cohort and (rate is None or r['rate']==rate) and (block is None or r['block']==block) and r['silence']==silence]
    if not rr:continue
    row={'cohort':cohort,'rate':rate,'block':block,'silence':silence,'cases':len(rr)}
    for role in PLUGINS:row[role]={'mean_rmse':float(np.mean([r[role]['rmse'] for r in rr])),'max_abs_error':max(r[role]['max_abs_error'] for r in rr),
     'median_relative_rms_db':float(np.median([r[role]['relative_rms_db'] for r in rr])),'passes':sum(r[role]['passes_1e_minus6'] for r in rr)}
    for flag in ['rms_improved','rms_regressed','max_improved','max_regressed']:row[flag]=sum(r[flag] for r in rr)
    summary.append(row)
 max_regressions=[r for r in rows if r['max_regressed']];report={'scope':'Actual frozen signed VST3 complete recordings. No alignment, startup removal, level fitting or output normalization. All actual audio bytes equal the locked native outputs.',
  'native_byte_matches':{role:len(p['rows']) for role,p in proofs.items()},'tolerance':1e-6,'summaries':summary,'max_regressions':max_regressions,
  'rms_regressions':[r for r in rows if r['rms_regressed']],'rows':rows}
 dump(OUT/'results.json',report);dump(OUT/'max-regressions.json',max_regressions)
 lines=['# Actual VST3 verification of frozen v5 candidate','',report['scope'],'',
  'Both0.2.4 and0.2.5 match all90 main and12 odd-block native recordings byte for byte (204 matches). The odd-block subset reuses main input files and is not another independent dataset.','',
  '| Cohort | Rate/block | Kind | Cases | Pass before/after | Mean RMS before | Mean RMS after | Worst before | Worst after | RMS improved/regressed | Max improved/regressed |',
  '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 for r in summary:
  a,b=r['v024'],r['v025'];lines.append(f"| {r['cohort']} | {r['rate'] or 'all'}/{r['block'] or '-'} | {'silence' if r['silence'] else 'audio'} | {r['cases']} | {a['passes']}/{b['passes']} | {a['mean_rmse']:.9g} | {b['mean_rmse']:.9g} | {a['max_abs_error']:.9g} | {b['max_abs_error']:.9g} | {r['rms_improved']}/{r['rms_regressed']} | {r['max_improved']}/{r['max_regressed']} |")
 lines+=['','Every maximum-error regression:','','| Cohort | Rate/block | Case | Probe | Max before | Max after | Increase FS |','|---|---|---|---|---:|---:|---:|']
 for r in max_regressions:lines.append(f"| {r['cohort']} | {r['rate']}/{r['block']} | {r['case']} | {r['probe']} | {r['v024']['max_abs_error']:.12g} | {r['v025']['max_abs_error']:.12g} | {r['max_error_increase_fs']:.12g} |")
 lines+=['','No model/source changes or refitting followed these observations. Every failure and regression remains in results.json. This verification establishes that the native validation describes the actual VST3 artifact, not universal sample equality.']
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps({'summaries':summary,'max_regression_count':len(max_regressions),'largest_max_error_increase_fs':max(r['max_error_increase_fs'] for r in max_regressions)},indent=2),flush=True)


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['baseline','candidate','all','analyze']);a=p.parse_args()
 if a.command in ['baseline','all']:run_stage('v024')
 if a.command in ['candidate','all']:run_stage('v025')
 if a.command in ['all','analyze']:analyze()

if __name__=='__main__':main()
