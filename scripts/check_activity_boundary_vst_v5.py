#!/usr/bin/env python3
"""Check the identified adjacent-float activity boundary through the actual VST3."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'measurements/refinement-v5-2026-12-15/idle/threshold-identify'
OUT=ROOT/'measurements/refinement-v5-2026-12-15/actual-boundary'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if (OUT/'LOCK.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    plugin=ROOT/'dist/0.2.5/FATSTACK.vst3';binary=plugin/'Contents/MacOS/FATSTACK'
    assert sha(binary)=='732684206d48ebe813ffb4038ef2d2bca128460fbcb8c9f85c3cd86ac3ad8536'
    plan=OUT/'plan-candidate.json'
    plan.write_text(json.dumps({'cases':[{'name':'F100','parameters':{
        'Output':.8,'Fatness':1.,'Color':0.,'Gain':.5}}]},indent=2)+'\n')
    selected=[]
    for rate in [44100,48000,96000]:
        for bits in [0x3727c57f,0x3727c580,0x3727c581]:
            for channels in ['mono_left','dual']:
                name=f'{bits:08x}_{channels}.wav';target=OUT/f'input-{rate}'/name
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(DATA/f'input-{rate}'/name,target)
                selected.append({'rate':rate,'name':name,'bits':bits,'sha256':sha(target)})
    (OUT/'LOCK.json').write_text(json.dumps({'scope':'Identification-data regression, not unseen validation.',
        'binary_sha256':sha(binary),'inputs':selected},indent=2)+'\n')
    rows=[]
    for rate in [44100,48000,96000]:
        dest=OUT/f'vst-{rate}'
        with (OUT/f'vst-{rate}.log').open('w') as log:
            subprocess.run([str(ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'),
                '--plugin',str(plugin),'--input',str(OUT/f'input-{rate}'),'--output',str(dest),
                '--plan',str(plan),'--sample-rate',str(rate)],check=True,stdout=log,stderr=subprocess.STDOUT)
        for item in [r for r in selected if r['rate']==rate]:
            name=item['name'];_,x=wavfile.read(OUT/f'input-{rate}'/name)
            _,y=wavfile.read(DATA/f'reference-{rate}/F100'/name)
            _,z=wavfile.read(dest/'F100'/name)
            active_reference=bool(np.max(abs(y.astype(float)-x.astype(float)))>1e-7)
            active_candidate=bool(np.max(abs(z.astype(float)-x.astype(float)))>1e-7)
            assert active_reference==active_candidate==(item['bits']>0x3727c580)
            e=z.astype(float)-y.astype(float)
            rows.append({**item,'reference_active':active_reference,'candidate_active':active_candidate,
                'raw_max_error':float(np.max(abs(e))),'raw_rms_error':float(np.sqrt(np.mean(e*e))),
                'passing_1e_6':bool(np.max(abs(e))<=1e-6),
                'inactive_left_channel_exact_identity':bool(np.array_equal(x[:,0],z[:,0])) if not active_candidate else None,
                'candidate_audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()})
    assert sha(binary)=='732684206d48ebe813ffb4038ef2d2bca128460fbcb8c9f85c3cd86ac3ad8536'
    result={'boundary_classifications_match':len(rows),'raw_passes_1e_6':sum(r['passing_1e_6'] for r in rows),
        'warning':'Correct activation classification does not establish active-filter waveform equality.', 'rows':rows}
    (OUT/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print({k:v for k,v in result.items() if k!='rows'})


if __name__=='__main__':main()
