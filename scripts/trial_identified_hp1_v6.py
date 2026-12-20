#!/usr/bin/env python3
"""Private complete-path trial of independently validated HP1 arithmetic."""
import hashlib
import json
from pathlib import Path
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.io import wavfile

import validate_idle_gate_regression_v5 as api

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v6-2026-12-15/hp1-whole-path'
BASELINE_SHA='6fd286c1f4768fdfc87805a5164559564360b8c59b7d6a594540f39715e1b1ee'

FLOAT_METHOD=r'''
    double processMeasured(float x) {
        float y=static_cast<float>(c.b0)*x;
        y=std::fma(static_cast<float>(c.b1),static_cast<float>(x1),y);
        y=std::fma(static_cast<float>(c.b2),static_cast<float>(x2),y);
        y=std::fma(-static_cast<float>(c.a1),static_cast<float>(y1),y);
        y=std::fma(-static_cast<float>(c.a2),static_cast<float>(y2),y);
        if(!std::isfinite(y)) { reset();return 0; }
        x2=x1;x1=x;y2=y1;y1=y;
        return y;
    }
'''
RESET=r'''
        identifiedHp1=highpassStartup?1:std::abs(sampleRate-48000.)<.5?2:std::abs(sampleRate-96000.)<.5?3:0;
        if(identifiedHp1==1) {
            measuredB0=fatstackMath::fromBits(0x38529c89);
            measuredA1=fatstackMath::fromBits(0x3ffd47f6);
            measuredA2=fatstackMath::fromBits(0x3f7a9d15);
        } else if(identifiedHp1==2) {
            measuredB0=fatstackMath::fromBits(0x3f7f8019);
            measuredA1=fatstackMath::fromBits(0xbfff7ffc);
            measuredA2=fatstackMath::fromBits(0x3f7f006c);
        } else if(identifiedHp1==3) {
            measuredB0=fatstackMath::fromBits(0x3f7fc004);
            measuredA1=fatstackMath::fromBits(0xbfffbffd);
            measuredA2=fatstackMath::fromBits(0x3f7f8016);
        }
'''
COEFFICIENTS=r'''
                if(identifiedHp1) {
                    p[n].hp[0]={measuredB0,-2.f*measuredB0,measuredB0,measuredA1,measuredA2};
                    if(identifiedHp1==1 && activated && startupPhase<32) {
                        measuredB0+=fatstackMath::fromBits(0x3cff7183);
                        measuredA1+=fatstackMath::fromBits(0xbdfe5e50);
                        measuredA2+=.00052487850189208984375f;
                    }
                }
'''


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,r):p.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')


def prepare():
    source=ROOT/'plugins/Fatstack/src/Fatstack.cpp';assert sha(source)==BASELINE_SHA
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True);base=source.read_text();(OUT/'baseline.cpp').write_text(base)
    point='    double process(double x) {';assert base.count(point)==1
    modified=base.replace(point,FLOAT_METHOD+'\n'+point)
    point='        idleGates = {};';assert modified.count(point)==1;modified=modified.replace(point,RESET+'\n'+point)
    point='                if(activated && startupPhase<=32)++startupPhase;';assert modified.count(point)==1
    modified=modified.replace(point,COEFFICIENTS+'\n'+point)
    point='                    b[ch][n]=awake?filters[ch][stage].process(a[ch][n]):a[ch][n];';assert modified.count(point)==1
    modified=modified.replace(point,'''                    b[ch][n]=!awake?a[ch][n]:(stage==0 && identifiedHp1)
                        ?filters[ch][stage].processMeasured(static_cast<float>(a[ch][n]))
                        :filters[ch][stage].process(a[ch][n]);''')
    point='    const Tables& tables;';assert modified.count(point)==1
    modified=modified.replace(point,'    int identifiedHp1=0;\n    float measuredB0=1,measuredA1=0,measuredA2=0;\n'+point)
    (OUT/'hp1_keep_gain.cpp').write_text(modified)
    point='        linearGain = db(parameters[4]);';assert modified.count(point)==1
    public=modified.replace(point,point+'''
        if(std::abs(sampleRate-44100.)<.5 || std::abs(sampleRate-48000.)<.5 || std::abs(sampleRate-96000.)<.5)
            linearGain=double(fatstackMath::decibels(1.f))*limiterUnityGain;''')
    (OUT/'hp1_public_gain.cpp').write_text(public)
    dump(OUT/'DECLARATION.json',{'scope':'Existing regression data selection only. New full-plugin reference validation required before accepting a source change.',
        'baseline_sha256':BASELINE_SHA,'models':['baseline','hp1_keep_gain','hp1_public_gain'],
        'numerics':'Measured HP1 constants and float DFI/FMA at three identified rates; stable original path elsewhere. Guard resets only on numerical overflow.',
        'normalization_alternative':'Keep prior fitted scalar versus public fast_db(1)*P, a predeclared physical normalization from independent isolation; no fitted scalar.',
        'selection':'Require lower mean complete and post500ms RMS at every rate, and no cohort/rate raw-maximum regression above1e-6. Retain every strict per-case regression. Otherwise preserve as research until HP2 is identified.',
        'dependencies':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'plugins/Fatstack/src/FastApproxMath.h',
            ROOT/'measurements/refinement-v6-2026-12-15/startup/hp44100-discriminator/HP1-model.cpp',
            ROOT/'measurements/refinement-v6-2026-12-15/hp-identification/hp1-isolation/fresh/COEFFICIENT-FREEZE.json']},
        'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')}})


def evaluate():
    lock=json.loads((OUT/'DECLARATION.json').read_text())
    for p,h in lock['dependencies'].items():assert sha(ROOT/p)==h,p
    for p,h in lock['sources'].items():assert sha(OUT/p)==h,p
    output=OUT/'results.json'
    if output.exists():raise FileExistsError(output)
    prior=json.loads((ROOT/'measurements/refinement-v5-2026-12-15/idle-gate-corrected-regression/results.json').read_text())
    expected={api.key(r):r for r in prior['rows']};records=api.records()
    sources={label:OUT/(label+'.cpp') for label in lock['models']};all_rows={}
    with tempfile.TemporaryDirectory(prefix='fatstack-hp1-whole-') as temp:
        renderers=api.compile_models(sources,temp)
        for label,renderer in renderers.items():
            def one(r):
                sr,x=wavfile.read(r['input']);_,y=wavfile.read(r['reference'])
                z=api.render_audio(renderer,x,sr,r['block'],r['parameters'],r['events'])
                row={**api.describe(r),'silence':not bool(np.any(x)),'raw':api.metrics(z,y),
                     'settled':api.metrics(z[round(.5*sr):],y[round(.5*sr):]),
                     'audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()}
                if label=='baseline':assert row['audio_sha256']==expected[api.key(r)]['native_audio_sha256'],api.key(r)
                return row
            with ThreadPoolExecutor(max_workers=4) as pool:all_rows[label]=list(pool.map(one,records))
    summary=[];regressions=[]
    for label in lock['models']:
        for cohort in [None,'matrix','reused108']:
            for rate in [None,44100,48000,96000]:
                rr=[r for r in all_rows[label] if not r['silence'] and (rate is None or r['rate']==rate) and(cohort is None or r['cohort']==cohort)]
                row={'model':label,'cohort':cohort,'rate':rate,'cases':len(rr)}
                for window in ['raw','settled']:
                    row[window]={'mean_rmse':float(np.mean([r[window]['rmse'] for r in rr])),
                        'max_abs_error':max(r[window]['max_abs_error'] for r in rr),
                        'passes_1e_6':sum(r[window]['passes_1e_minus6'] for r in rr)}
                summary.append(row)
        if label!='baseline':
            for a,b in zip(all_rows['baseline'],all_rows[label]):
                assert api.key(a)==api.key(b)
                if b['raw']['rmse']>a['raw']['rmse'] or b['raw']['max_abs_error']>a['raw']['max_abs_error']:
                    regressions.append({'model':label,**api.describe(b),'baseline':a['raw'],'candidate':b['raw']})
    dump(output,{'declaration':lock,'summaries':summary,'regressions':regressions,'rows':all_rows})
    print(json.dumps([r for r in summary if r['cohort'] is None],indent=2))


if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['prepare']:prepare()
    elif sys.argv[1:] == ['evaluate']:evaluate()
    else:raise SystemExit('Usage: trial_identified_hp1_v6.py prepare|evaluate')
