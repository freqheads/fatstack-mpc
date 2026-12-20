#!/usr/bin/env python3
"""Evaluate the locked idle model on fresh complete recordings, without fitting."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle/unseen-seed2026121525'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    result=OUT/'native-results.json'
    if result.exists():raise FileExistsError(result)
    lock=json.loads((OUT/'candidate-lock.json').read_text())
    for p,h in lock['source_hashes'].items():assert sha(ROOT/p)==h,p
    spec=importlib.util.spec_from_file_location('locked_native_api',OUT/'native-api-snapshot.py')
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);api.ROOT=ROOT
    sources={'v024':ROOT/'measurements/refinement-v5-2026-12-15/idle/gate-trial/baseline.cpp',
             'v025':ROOT/lock['candidate_source']}
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-idle-unseen-') as temp:
        renderers=api.compile_models(sources,temp)
        for rate in [44100,48000,96000]:
            plans=json.loads((OUT/f'plan-candidate-{rate}.json').read_text())['cases']
            for case in plans:
                for inp in sorted((OUT/f'input-{rate}').glob('*.wav')):
                    sr,x=wavfile.read(inp);rr,y=wavfile.read(OUT/f'reference-{rate}'/case['name']/inp.name)
                    assert sr==rr==rate and x.shape==y.shape
                    outputs={}
                    for label,renderer in renderers.items():
                        z=api.render_audio(renderer,x,rate,128,case['parameters'],case.get('events',[]))
                        assert np.isfinite(z).all()
                        path=OUT/f'native-{label}-{rate}'/case['name']/inp.name
                        path.parent.mkdir(parents=True,exist_ok=True)
                        if path.exists():raise FileExistsError(path)
                        wavfile.write(path,rate,z);outputs[label]=z
                    row={'rate':rate,'case':case['name'],'probe':inp.name,'named_silence':inp.stem=='digital_silence',
                         'input_sha256':sha(inp),'reference_sha256':sha(OUT/f'reference-{rate}'/case['name']/inp.name)}
                    for label,z in outputs.items():
                        row[label]={**api.metrics(z,y),'audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()}
                    row['rms_improved']=row['v025']['rmse']<row['v024']['rmse']
                    row['rms_regressed']=row['v025']['rmse']>row['v024']['rmse']
                    row['max_improved']=row['v025']['max_abs_error']<row['v024']['max_abs_error']
                    row['max_regressed']=row['v025']['max_abs_error']>row['v024']['max_abs_error']
                    rows.append(row)
    summaries=[]
    for rate in [None,44100,48000,96000]:
        for silence in [False,True]:
            rr=[r for r in rows if (rate is None or r['rate']==rate) and r['named_silence']==silence]
            summary={'rate':rate,'named_silence':silence,'cases':len(rr)}
            for label in sources:
                summary[label]={'mean_rmse':float(np.mean([r[label]['rmse'] for r in rr])),
                    'maximum_sample_error':max(r[label]['max_abs_error'] for r in rr),
                    'passing_1e_6':sum(r[label]['passes_1e_minus6'] for r in rr)}
            for k in ['rms_improved','rms_regressed','max_improved','max_regressed']:
                summary[k]=sum(r[k] for r in rr)
            summaries.append(summary)
    report={'scope':'Independent native compiled core validation; actual VST3 artifact check is separate.',
        'seed':2026121525,'primary':'complete unaligned recordings','fitting':False,'gain_normalization':False,
        'locked_candidate':lock,'summaries':summaries,'rows':rows,
        'regressions':[r for r in rows if r['rms_regressed'] or r['max_regressed']]}
    for p,h in lock['source_hashes'].items():assert sha(ROOT/p)==h,p
    result.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summaries[:2],indent=2))


if __name__=='__main__':main()
