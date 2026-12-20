#!/usr/bin/env python3
"""Isolate the second cold44.1 kHz HP using the frozen HP1 inverse model."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT/'measurements/refinement-v6-2026-12-15/startup/hp2-cold44100'
HP1 = ROOT.parent/'hp44100-discriminator'
HOST = PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATE=44100
FRAMES=64
THRESHOLD=float.fromhex('0x1.4f8bp-17')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def bits(word):return np.array([word],np.uint32).view(np.float32)[0]


def coefficients():
    b,a=bits(0x38529c89),bits(0x3ffd47f6)
    result=[]
    for n in range(FRAMES):
        result.append((b,a,bits(0x3f7a9d15+min(n,32)*0x2266)))
        if n<32:b=np.float32(b+bits(0x3cff7183));a=np.float32(a+bits(0xbdfe5e50))
    return result


COEFFICIENTS=coefficients()


def step(x,state,coef):
    x1,x2,y1,y2=state;b,a1,a2=coef
    y=np.float32(float(b)*float(x))
    y=np.float32(-2*float(b)*float(x1)+float(y))
    y=np.float32(float(b)*float(x2)+float(y))
    y=np.float32(-float(a1)*float(y1)+float(y))
    y=np.float32(-float(a2)*float(y2)+float(y))
    return y,(x,x1,y,y1)


def inverse(target):
    target=np.asarray(target,np.float32)
    state=(np.float32(0),)*4
    inputs=[];outputs=[]
    for desired,coef in zip(target,COEFFICIENTS):
        x1,x2,y1,y2=state;b,a1,a2=coef
        guess=np.float32((float(desired)+2*float(b)*float(x1)-float(b)*float(x2)+float(a1)*float(y1)+float(a2)*float(y2))/float(b))
        candidates=[guess]
        lower=upper=guess
        for _ in range(16):
            lower=np.nextafter(lower,np.float32(-np.inf));upper=np.nextafter(upper,np.float32(np.inf))
            candidates.extend((lower,upper))
        chosen=min(candidates,key=lambda x:(abs(float(step(x,state,coef)[0])-float(desired)),abs(float(x))))
        out,state=step(chosen,state,coef)
        inputs.append(chosen);outputs.append(out)
    return np.array(inputs,np.float32),np.array(outputs,np.float32)


def declare():
    path=ROOT/'GUARD-CONSTRUCTION-LOCK.json'
    if path.exists():raise FileExistsError(path)
    source=HP1/'HP1-model.cpp'
    assert sha(source)==json.loads((HP1/'HP1-FULL-MODEL-LOCK.json').read_text())['model_sha256']
    write(path,{'script_sha256':sha(Path(__file__)),'hp1_source_sha256':sha(source),
        'sample_rate':RATE,'frames':FRAMES,'host_block':1,
        'guard_targets':['(n+1)*2^-16','(n+1)*nextafter(public_minus100,+infinity)'],
        'construction':'Invert frozen HP1 chained float-FMA model, selecting nearest output among analytic inverse guess and16 neighboring float inputs in each direction.',
        'hard_limits':{'maximum_absolute_input':32,'maximum_absolute_predicted_hp1_guard_output':.002,'maximum_guard_target_error':2e-6},
        'reference_acceptance':'All complete reference guard samples must remain strictly below downstreamwakefloor; inferred actual HP1output must wakeHP2 atframe0. Otherwise stop identification and retain failure.',
        'left_probe_policy':'If a guard passes, inverse HP1 to sparse desired HP2input ±2^-23; verify complete reference bothchannels below downstreamwakefloor. Freeze inputs before rendering.',
        'scope':'Bounded analytic isolation only, no physical fitting, no product/core/Git/device changes.'})
    print('Locked guard construction before reference audio',flush=True)


def guards():
    lock=json.loads((ROOT/'GUARD-CONSTRUCTION-LOCK.json').read_text())
    assert lock['script_sha256']==sha(Path(__file__))
    folder=ROOT/'guard-input'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir()
    records=[]
    for name,amp in [('power2',2.0**-16),('boundary',float(np.nextafter(np.float32(THRESHOLD),np.float32(np.inf))))]:
        target=np.float32((np.arange(FRAMES)+1)*amp)
        x,y=inverse(target)
        record={'name':name,'input_peak':float(np.max(abs(x))),'predicted_hp1_output_peak':float(np.max(abs(y))),
            'predicted_hp1_minimum_guard_output':float(np.min(y)), 'target_max_error':float(np.max(abs(y.astype(float)-target))),
            'hp1_guard_wakes_hp2_frame0':bool(y[0]>THRESHOLD)}
        assert record['input_peak']<=32 and record['predicted_hp1_output_peak']<=.002 and record['target_max_error']<=2e-6 and record['hp1_guard_wakes_hp2_frame0']
        stereo=np.column_stack((np.zeros(FRAMES,np.float32),x))
        path=folder/(name+'.wav');wavfile.write(path,RATE,stereo)
        record['input_sha256']=sha(path);records.append(record)
        np.save(ROOT/f'guard-{name}-predicted-hp1.npy',y)
    write(ROOT/'guard-inputs.json',{'construction_lock_sha256':sha(ROOT/'GUARD-CONSTRUCTION-LOCK.json'),'records':records})
    write(ROOT/'plan.json',{'cases':[{'name':'F0','parameters':{'0':0,'1':0,'2':.5}}]})
    print(json.dumps(records,indent=2),flush=True)


def render(suite):
    source=ROOT/(suite+'-input');destination=ROOT/(suite+'-reference')
    if destination.exists():raise FileExistsError(destination)
    command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(source),'--output',str(destination),
        '--plan',str(ROOT/'plan.json'),'--sample-rate',str(RATE),'--block-size','1']
    with (ROOT/(suite+'-render.log')).open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    write(ROOT/(suite+'-provenance.json'),{'command':command,'host_sha256':sha(HOST),
        'reference_binary_sha256':sha(next((REFERENCE/'Contents/MacOS').iterdir())),
        'inputs':{p.name:sha(p) for p in source.glob('*.wav')},
        'outputs':{p.name:sha(p) for p in (destination/'F0').glob('*.wav')}})
    print('Rendered',suite,flush=True)


def inspect_guards():
    records=[]
    for p in sorted((ROOT/'guard-reference/F0').glob('*.wav')):
        output=wavfile.read(p)[1]
        peak=float(np.max(abs(output)))
        records.append({'name':p.stem,'reference_complete_peak':peak,
            'strictly_below_downstream_wake':peak<THRESHOLD,
            'reference_first8_right':output[:8,1].astype(float).tolist()})
    write(ROOT/'guard-validation.json',{'wake_threshold':THRESHOLD,'records':records,
        'all_guards_pass':all(r['strictly_below_downstream_wake'] for r in records)})
    print(json.dumps(records,indent=2),flush=True)


def probes():
    validation=json.loads((ROOT/'guard-validation.json').read_text())
    passed=[r for r in validation['records'] if r['strictly_below_downstream_wake']]
    selected=min(passed,key=lambda r:r['reference_complete_peak'])['name']
    folder=ROOT/'probe-input'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir()
    right=wavfile.read(ROOT/'guard-input'/f'{selected}.wav')[1][:,1]
    records=[]
    for onset in range(41):
        for sign in (1,-1):
            target=np.zeros(FRAMES,np.float32);target[onset]=sign*2.0**-23
            x,y=inverse(target)
            assert np.max(abs(x))<=32 and np.isfinite(x).all()
            name=f'impulse_{onset:02}_{"positive" if sign>0 else "negative"}'
            path=folder/(name+'.wav');wavfile.write(path,RATE,np.column_stack((x,right)))
            records.append({'file':path.name,'onset':onset,'sign':sign,'input_peak':float(np.max(abs(x))),
                'predicted_hp1_left_peak':float(np.max(abs(y))),'input_sha256':sha(path)})
            np.save(ROOT/(name+'-predicted-hp1.npy'),y)
    for sign in (1,-1):
        target=np.zeros(FRAMES,np.float32);target[7]=sign*2.0**-24
        x,y=inverse(target);name=f'half_07_{"positive" if sign>0 else "negative"}'
        path=folder/(name+'.wav');wavfile.write(path,RATE,np.column_stack((x,right)))
        records.append({'file':path.name,'onset':7,'sign':sign,'half_amplitude':True,'input_sha256':sha(path)})
        np.save(ROOT/(name+'-predicted-hp1.npy'),y)
    write(ROOT/'probe-input-lock.json',{'selected_guard':selected,
        'selection_rule':'Minimum complete reference guard peak among the two predeclared guards that pass the strict downstreamwake boundary.',
        'guard_validation_sha256':sha(ROOT/'guard-validation.json'),
        'guard_construction_v1_sha256':sha(ROOT/'guard-construction-v1.py'),
        'hp1_source_sha256':sha(HP1/'HP1-model.cpp'),
        'construction_script_sha256':sha(Path(__file__)),
        'inputs':records,'model': 'Known HP1 float model gives HP2 input; paired signs preserve and diagnose tiny reference zero-history bias.',
        'acceptance':'All full reference outputs must remain below downstreamwakefloor, otherwise retain failedcases and do not claim isolatedHP2.'})
    print('Frozen84pairedinverseprobes',flush=True)


def inspect_probes():
    rows=[]
    for p in sorted((ROOT/'probe-reference/F0').glob('*.wav')):
        y=wavfile.read(p)[1]
        rows.append({'file':p.name,'reference_peak':float(np.max(abs(y))),
            'left_peak':float(np.max(abs(y[:,0]))),'right_peak':float(np.max(abs(y[:,1]))),
            'below_downstream_wake':bool(np.max(abs(y))<THRESHOLD)})
    write(ROOT/'probe-isolation-validation.json',{'rows':rows,'all_pass':all(r['below_downstream_wake'] for r in rows),
        'probe_input_lock_sha256':sha(ROOT/'probe-input-lock.json')})
    print('Isolated',sum(r['below_downstream_wake'] for r in rows),'/',len(rows),'worst',max(r['reference_peak'] for r in rows),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('declare','guards','render','inspect-guards','probes','inspect-probes'))
    p.add_argument('--suite',default='guard')
    a=p.parse_args()
    if a.command=='declare':declare()
    elif a.command=='guards':guards()
    elif a.command=='render':render(a.suite)
    elif a.command=='inspect-guards':inspect_guards()
    elif a.command=='probes':probes()
    else:inspect_probes()


if __name__=='__main__':main()
