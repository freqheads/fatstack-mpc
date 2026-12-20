#!/usr/bin/env python3
"""Separate Color sample arithmetic from target/ramp law using existing data."""
from pathlib import Path
import hashlib
import json
import sys
import trial_identified_hp1_v6 as trial

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v6-2026-12-15/color-state-whole-path'
PAIR=ROOT/'measurements/refinement-v6-2026-12-15/hp-pair-whole-path'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    lock=json.loads((PAIR/'DECLARATION.json').read_text())
    source=PAIR/'hp_pair_public_gain.cpp';assert sha(source)==lock['sources'][source.name]
    (OUT/'baseline.cpp').write_bytes((PAIR/'baseline.cpp').read_bytes())
    (OUT/'paired_hp.cpp').write_bytes(source.read_bytes())
    s=source.read_text();point='(stage<2 && identifiedHpPair)';assert s.count(point)==1
    s=s.replace(point,'(identifiedHpPair)')
    (OUT/'paired_hp_float_color_state.cpp').write_text(s)
    record={'scope':'Bounded diagnostic on old regression data only. No production change or exact-Color-law claim.',
        'models':['baseline','paired_hp','paired_hp_float_color_state'],
        'hypothesis':'Same chained-FMA float state as causally established HPs, with original Color target and interpolation unchanged. This separates sample arithmetic from coefficient-generation changes.',
        'difference':'One branch extends processMeasured to Color at44.1/48/96 only. No new target formula, coefficient ramp or parameter fit.',
        'selection':lock['selection'],'dependencies':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/trial_identified_hp1_v6.py',ROOT/'plugins/Fatstack/src/FastApproxMath.h']},
        'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')}}
    (OUT/'DECLARATION.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['evaluate']:
        trial.OUT=OUT;trial.evaluate()
    else:raise SystemExit('Usage: trial_color_precision_v6.py prepare|evaluate')
