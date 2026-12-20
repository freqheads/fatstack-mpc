#!/usr/bin/env python3
"""Freeze new idle/re-entry probes before selecting and validating a gate model."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle/unseen-seed2026121525'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(44100,48000,96000)
SEED=2026121525


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')


def parameters(reference,f,c,g):
    return {'0':f,'1':c,'2':.5+g/72} if reference else {'Output':.8,'Fatness':f,'Color':c,'Gain':.5+g/48}


def prepare():
    if (OUT/'prepared.json').exists():
        raise FileExistsError(OUT)
    settings=[('F0',0.,0.,0.),('F2',.02,0.,0.),('F24',.24,0.,0.),
              ('F63_C37_Gneg7',.63,.37,-7.),('F88_C91_Gpos5',.88,.91,5.),
              ('automated',.45,.20,0.)]
    records=[]
    for rate in RATES:
        n=round(3.4*rate)+91;t=np.arange(n)/rate
        base=np.column_stack((3.7e-6*np.sin(2*np.pi*761*t+.7),
                              2.3e-6*np.cos(2*np.pi*1297*t+.13)))
        signals={'digital_silence':np.zeros_like(base)}
        x=base.copy()
        for start,stop,scale in [(.071,.093,.09),(2.167,2.193,.13)]:
            mask=(t>=start)&(t<stop)
            x[mask,0]+=scale*np.sin(2*np.pi*3701*t[mask]+.31)
            x[mask,1]-=scale*.53*np.cos(2*np.pi*173*t[mask]+.51)
        signals['quiet_reentry']=x
        amp=np.where(t<1.45,2.7e-6,np.where(t<2.45,8.3e-6,1.13e-5))
        x=amp[:,None]*np.column_stack((np.sin(2*np.pi*6701*t+.3),np.cos(2*np.pi*583*t+.4)))
        x[49]+=[.067,-.043];signals['threshold_ladder']=x
        rng=np.random.default_rng(SEED+rate);x=rng.standard_normal((n,2))
        signals['cold_quiet_noise']=x*(6.2e-6/np.max(abs(x)))
        x=base.copy()
        mask=(t>=.113)&(t<.153);x[mask,0]+=.071*np.sin(2*np.pi*1193*t[mask])
        mask=(t>=2.319)&(t<2.347);x[mask,1]-=.063*np.cos(2*np.pi*2477*t[mask]+.7)
        signals['alternating_channel_reentry']=x
        for name,audio in signals.items():
            p=OUT/f'input-{rate}/{name}.wav';p.parent.mkdir(parents=True,exist_ok=True)
            if p.exists():raise FileExistsError(p)
            wavfile.write(p,rate,audio.astype(np.float32))
            records.append({'file':str(p.relative_to(OUT)),'sha256':sha(p),'rate':rate,'frames':n})
        for role in ['reference','candidate']:
            cases=[]
            for name,f,c,g in settings:
                case={'name':name,'parameters':parameters(role=='reference',f,c,g)}
                if name=='automated':
                    case['events']=[{'frame':round(s*rate)+off,'parameters':parameters(role=='reference',f1,c1,g1)}
                        for s,off,f1,c1,g1 in [(.421,7,.81,.65,-11.),(1.879,11,.02,.04,10.),(2.773,3,.36,.09,-5.)]]
                cases.append(case)
            write(OUT/f'plan-{role}-{rate}.json',{'cases':cases})
    write(OUT/'prepared.json',{'seed':SEED,'rates':RATES,'settings':settings,'files':records,
        'plans':{str(p.relative_to(OUT)):sha(p) for p in OUT.glob('plan-*.json')},
        'purpose':'New independent full-render validation; no output alignment, gain fitting, trimming, or latency correction.',
        'candidate_policy':'Choose/freeze model using earlier regression data before rendering any new reference audio.'})


def reference():
    lock=json.loads((OUT/'candidate-lock.json').read_text())
    for p,h in lock['source_hashes'].items():assert sha(ROOT/p)==h,p
    prepared=json.loads((OUT/'prepared.json').read_text())
    for r in prepared['files']:assert sha(OUT/r['file'])==r['sha256']
    for p,h in prepared['plans'].items():assert sha(OUT/p)==h
    for rate in RATES:
        dest=OUT/f'reference-{rate}'
        if dest.exists():raise FileExistsError(dest)
        with (OUT/f'reference-{rate}.log').open('w') as log:
            subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(OUT/f'input-{rate}'),
                '--output',str(dest),'--plan',str(OUT/f'plan-reference-{rate}.json'),
                '--sample-rate',str(rate),'--block-size','128'],check=True,stdout=log,stderr=subprocess.STDOUT)
    write(OUT/'reference-hashes.json',{str(p.relative_to(OUT)):sha(p) for p in OUT.glob('reference-*/*/*.wav')})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','reference'])
    args=p.parse_args();globals()[args.command]()
