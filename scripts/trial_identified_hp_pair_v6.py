#!/usr/bin/env python3
"""Private complete-path trial of both causally identified high-pass sections."""
import hashlib
import json
from pathlib import Path
import sys

import trial_identified_hp1_v6 as trial

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v6-2026-12-15/hp-pair-whole-path'
OLD=ROOT/'measurements/refinement-v6-2026-12-15/hp1-whole-path'

RESET=r'''
        if(identifiedHp1==1) {
            measuredSecondB0=fatstackMath::fromBits(0x38529c89);
            measuredSecondA1=fatstackMath::fromBits(0x3ffd47f6);
            measuredSecondA2=fatstackMath::fromBits(0x3f7a9d15);
        } else if(identifiedHp1==2) {
            measuredSecondB0=fatstackMath::fromBits(0x3f7f4040);
            measuredSecondA1=fatstackMath::fromBits(0xbfff4000);
            measuredSecondA2=fatstackMath::fromBits(0x3f7e8101);
        } else if(identifiedHp1==3) {
            measuredSecondB0=fatstackMath::fromBits(0x3f7fa00c);
            measuredSecondA1=fatstackMath::fromBits(0xbfff9ffc);
            measuredSecondA2=fatstackMath::fromBits(0x3f7f4039);
        }
'''
COEFFICIENTS=r'''
                if(identifiedHp1) {
                    p[n].hp[1]={measuredSecondB0,-2.f*measuredSecondB0,measuredSecondB0,measuredSecondA1,measuredSecondA2};
                    if(identifiedHp1==1 && activated && startupPhase<32) {
                        measuredSecondB0+=fatstackMath::fromBits(0x3cff2c09);
                        measuredSecondA1+=fatstackMath::fromBits(0xbdfe3b7e);
                        measuredSecondA2+=.000458776950836181640625f;
                    }
                }
'''


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    oldlock=json.loads((OLD/'DECLARATION.json').read_text())
    assert sha(ROOT/'plugins/Fatstack/src/Fatstack.cpp')==trial.BASELINE_SHA
    (OUT/'baseline.cpp').write_bytes((OLD/'baseline.cpp').read_bytes())
    models=['baseline']
    for suffix in ['keep_gain','public_gain']:
        source=OLD/f'hp1_{suffix}.cpp';assert sha(source)==oldlock['sources'][source.name]
        text=source.read_text()
        point='        idleGates = {};';assert text.count(point)==1;text=text.replace(point,RESET+'\n'+point)
        point='                if(activated && startupPhase<=32)++startupPhase;';assert text.count(point)==1;text=text.replace(point,COEFFICIENTS+'\n'+point)
        point='(stage==0 && identifiedHp1)';assert text.count(point)==1;text=text.replace(point,'(stage<2 && identifiedHp1)')
        point='    const Tables& tables;';assert text.count(point)==1;text=text.replace(point,'    float measuredSecondB0=1,measuredSecondA1=0,measuredSecondA2=0;\n'+point)
        text=text.replace('identifiedHp1','identifiedHpPair')
        name='hp_pair_'+suffix;(OUT/f'{name}.cpp').write_text(text);models.append(name)
    dependencies=[Path(__file__),ROOT/'scripts/trial_identified_hp1_v6.py',ROOT/'plugins/Fatstack/src/FastApproxMath.h',
        ROOT/'measurements/refinement-v6-2026-12-15/startup/hp2-cold44100/HP-cascade-model.cpp',
        ROOT/'measurements/refinement-v6-2026-12-15/startup/hp2-cold44100/CASCADE-MODEL-LOCK.json',
        ROOT/'measurements/refinement-v6-2026-12-15/hp-identification/hp2-isolation/fresh/COEFFICIENT-FREEZE.json']
    record={'scope':'Existing 616-render regression selection. Both measured HP sections together; no coefficient fitting.',
        'baseline_sha256':trial.BASELINE_SHA,'models':models,
        'normalization_alternatives':oldlock['normalization_alternative'],'selection':oldlock['selection'],
        'dependencies':{str(p.relative_to(ROOT)):sha(p) for p in dependencies},
        'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')}}
    (OUT/'DECLARATION.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['evaluate']:
        trial.OUT=OUT;trial.evaluate()
    else:raise SystemExit('Usage: trial_identified_hp_pair_v6.py prepare|evaluate')
