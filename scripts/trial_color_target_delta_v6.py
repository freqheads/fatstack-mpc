#!/usr/bin/env python3
"""Test previous-target deltas separately from self-correcting coefficient ramps."""
from pathlib import Path
import hashlib
import json
import sys
import trial_identified_hp1_v6 as trial

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'measurements/refinement-v6-2026-12-15/color-ramp-whole-path'
OUT=ROOT/'measurements/refinement-v6-2026-12-15/color-target-delta-whole-path'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    lock=json.loads((OLD/'DECLARATION.json').read_text())
    for p,h in lock['sources'].items():assert sha(OLD/p)==h,p
    (OUT/'baseline.cpp').write_bytes((OLD/'baseline.cpp').read_bytes())
    (OUT/'paired_hp.cpp').write_bytes((OLD/'paired_hp.cpp').read_bytes())
    s=(OLD/'paired_hp_colour_ramp.cpp').read_text()
    point='    std::array<float,5> current{1,0,0,0,0}, delta{};';assert s.count(point)==1
    s=s.replace(point,'    std::array<float,5> current{1,0,0,0,0}, previousTarget{1,0,0,0,0}, delta{};')
    point='            for(size_t k=0;k<5;++k)delta[k]=(target[k]-current[k])*(1.f/32.f);';assert s.count(point)==1
    s=s.replace(point,'            for(size_t k=0;k<5;++k)delta[k]=(target[k]-previousTarget[k])*(1.f/32.f);\n            previousTarget=target;')
    point='        if(firstWake) { current=calculate(rate,frequency,gainDb);delta.fill(0.f); }';assert s.count(point)==1
    s=s.replace(point,'        if(firstWake) { current=previousTarget=calculate(rate,frequency,gainDb);delta.fill(0.f); }')
    (OUT/'paired_hp_colour_target_delta.cpp').write_text(s)
    record={'scope':'Old-data diagnostic of a new accumulation law; no new target fit or production change.',
        'models':['baseline','paired_hp','paired_hp_colour_target_delta'],
        'hypothesis':'Delta from newTarget−previousTarget, accumulate current32floatsteps without endpoint snapping. This allows cumulative history drift beyond16ULP; unlike rejected target−current self-correction.',
        'unchanged':'Measured HP pair, signal FMA kernel, BW1.893/public sqrt amplitude, zero-gain identity target, parameter smoothing and first Color wake.',
        'selection':lock['selection'],'dependencies':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/trial_identified_hp1_v6.py',ROOT/'plugins/Fatstack/src/FastApproxMath.h']},
        'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')}}
    (OUT/'DECLARATION.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['evaluate']:
        trial.OUT=OUT;trial.evaluate()
    else:raise SystemExit('Usage: trial_color_target_delta_v6.py prepare|evaluate')
