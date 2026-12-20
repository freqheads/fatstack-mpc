#!/usr/bin/env python3
"""Unchanged-model validation of odd host blocks and event-split activity timers."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
FRESH=ROOT/'measurements/refinement-v5-2026-12-15/idle/unseen-seed2026121525'
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle/odd-block-validation'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if (OUT/'LOCK.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    lock=json.loads((FRESH/'candidate-lock.json').read_text())
    candidate=ROOT/lock['candidate_source'];assert sha(candidate)==lock['source_hashes'][lock['candidate_source']]
    inp=OUT/'input-48000';inp.mkdir()
    for name in ['quiet_reentry.wav','digital_silence.wav']:
        shutil.copyfile(FRESH/'input-48000'/name,inp/name)
    chosen=['F0','F63_C37_Gneg7','automated']
    for role in ['reference','candidate']:
        plan=json.loads((FRESH/f'plan-{role}-48000.json').read_text())
        plan['cases']=[c for c in plan['cases'] if c['name'] in chosen]
        (OUT/f'plan-{role}.json').write_text(json.dumps(plan,indent=2)+'\n')
    sources={'v024':ROOT/'measurements/refinement-v5-2026-12-15/idle/gate-trial/baseline.cpp','v025':candidate}
    (OUT/'LOCK.json').write_text(json.dumps({'scope':'Additional predeclared block-size validation; model unchanged, no fitting.',
        'blocks':[63,65],'rate':48000,'cases':chosen,'candidate_sha256':sha(candidate),
        'files':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}},indent=2)+'\n')
    spec=importlib.util.spec_from_file_location('locked_native_api',FRESH/'native-api-snapshot.py')
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);api.ROOT=ROOT
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-odd-idle-') as temp:
        renderers=api.compile_models(sources,temp)
        for block in [63,65]:
            dest=OUT/f'reference-b{block}'
            with (OUT/f'reference-b{block}.log').open('w') as log:
                subprocess.run([str(ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'),
                    '--plugin','/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3','--input',str(inp),
                    '--output',str(dest),'--plan',str(OUT/'plan-reference.json'),
                    '--sample-rate','48000','--block-size',str(block)],check=True,stdout=log,stderr=subprocess.STDOUT)
            for case in json.loads((OUT/'plan-candidate.json').read_text())['cases']:
                for p in sorted(inp.glob('*.wav')):
                    _,x=wavfile.read(p);_,y=wavfile.read(dest/case['name']/p.name)
                    row={'block':block,'case':case['name'],'probe':p.name,'silence':p.stem=='digital_silence'}
                    for label,renderer in renderers.items():
                        z=api.render_audio(renderer,x,48000,block,case['parameters'],case.get('events',[]))
                        row[label]={**api.metrics(z,y),'audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()}
                    rows.append(row)
    audio=[r for r in rows if not r['silence']]
    summary={'cases':len(audio),'rms_improved':sum(r['v025']['rmse']<r['v024']['rmse'] for r in audio),
        'rms_regressed':sum(r['v025']['rmse']>r['v024']['rmse'] for r in audio),
        'mean_rms_v024':float(np.mean([r['v024']['rmse'] for r in audio])),
        'mean_rms_v025':float(np.mean([r['v025']['rmse'] for r in audio])),
        'max_v024':max(r['v024']['max_abs_error'] for r in audio),'max_v025':max(r['v025']['max_abs_error'] for r in audio)}
    assert sha(candidate)==lock['source_hashes'][lock['candidate_source']]
    (OUT/'results.json').write_text(json.dumps({'model_unchanged':True,'summary':summary,'rows':rows},indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
