#!/usr/bin/env python3
"""Private joint HP/Color precision hypothesis, constrained by direct measurements."""
from pathlib import Path
import hashlib
import json
import sys
import trial_identified_hp1_v6 as trial

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v6-2026-12-15/color-ramp-whole-path'
PAIR=ROOT/'measurements/refinement-v6-2026-12-15/hp-pair-own-wake/hp_pair_own_public_gain.cpp'

COLOUR=r'''
// Research hypothesis: coefficient accumulation and signal arithmetic both
// use floats. The first audio wake snaps; ordinary reactivation retains state.
struct MeasuredColourRamp {
    std::array<float,5> current{1,0,0,0,0}, delta{};
    static std::array<float,5> calculate(double rate,float frequency,float gainDb) {
#if defined(__clang__)
#pragma clang fp contract(off)
#endif
        if(gainDb==0.f) return {1,0,0,0,0};
        const float w=static_cast<float>(6.283185307179586476925286766559
            *std::min(double(frequency),rate*.45)/rate);
        const float sine=std::sin(w),cosine=std::cos(w);
        const float amplitude=std::sqrt(fatstackMath::decibels(gainDb));
        const float alpha=sine*std::sinh(static_cast<float>(std::log(2.))* .5f *1.893f*w/sine);
        const float scale=1.f/(1.f+alpha/amplitude);
        return {(1.f+alpha*amplitude)*scale,-2.f*cosine*scale,
                (1.f-alpha*amplitude)*scale,-2.f*cosine*scale,
                (1.f-alpha/amplitude)*scale};
    }
    Coefficients sample(double rate,float frequency,float gainDb,unsigned phase,bool firstWake) {
        if(phase==0) {
            const auto target=calculate(rate,frequency,gainDb);
            for(size_t k=0;k<5;++k)delta[k]=(target[k]-current[k])*(1.f/32.f);
        }
        if(firstWake) { current=calculate(rate,frequency,gainDb);delta.fill(0.f); }
        const Coefficients result{current[0],current[1],current[2],current[3],current[4]};
        for(size_t k=0;k<5;++k)current[k]+=delta[k];
        return result;
    }
};
'''


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    assert sha(PAIR)=='431d5f4838e39edb8b8137c0a046578de25eb4c29bc081546eb34538cc753dca'
    baseline=ROOT/'plugins/Fatstack/src/Fatstack.cpp';assert sha(baseline)==trial.BASELINE_SHA
    (OUT/'baseline.cpp').write_bytes(baseline.read_bytes());(OUT/'paired_hp.cpp').write_bytes(PAIR.read_bytes())
    s=PAIR.read_text();point='struct IdleGate {';assert s.count(point)==1;s=s.replace(point,COLOUR+'\n'+point)
    point='        idleGates = {};';assert s.count(point)==1;s=s.replace(point,'        measuredColour={};measuredColourHasRun=false;\n'+point)
    point='            float threshold,knee;';assert s.count(point)==1
    s=s.replace(point,point+'\n            float colourFrequency,colourGain;unsigned colourPhase;')
    point='                ++frameCount;';assert s.count(point)==1
    s=s.replace(point,'                p[n].colourFrequency=colorFrequencyState;p[n].colourGain=colorGainState;\n                p[n].colourPhase=unsigned(frameCount&31u);\n'+point)
    point='                for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n) {\n                    filters[ch][stage].c='
    assert s.count(point)==1
    insertion='''                if(stage==2 && identifiedHpPair) {
                    for(int n=0;n<count;++n) {
                        const bool firstWake=awake && !measuredColourHasRun;
                        p[n].eq=measuredColour.sample(sampleRate,p[n].colourFrequency,p[n].colourGain,
                                                     p[n].colourPhase,firstWake);
                        if(firstWake)measuredColourHasRun=true;
                    }
                }

'''
    s=s.replace(point,insertion+point)
    point='                    b[ch][n]=!awake?a[ch][n]:(stage<2 && identifiedHpPair)'
    assert s.count(point)==1;s=s.replace(point,'                    b[ch][n]=!awake?a[ch][n]:(identifiedHpPair)')
    point='    const Tables& tables;';assert s.count(point)==1
    s=s.replace(point,'    MeasuredColourRamp measuredColour{};bool measuredColourHasRun=false;\n'+point)
    (OUT/'paired_hp_colour_ramp.cpp').write_text(s)
    record={'scope':'Existing-data hypothesis selection, not production or recovered general Color law.',
        'models':['baseline','paired_hp','paired_hp_colour_ramp'],
        'new_constraints':['Both HP sections independently match fresh recordings with float DFI/FMA.',
            'Conditional C1 Color kernel also matches98304 fresh left samples with float DFI/FMA.',
            'C1 marginal target constraints favor sqrt(public_db(gain)) over excluded public_db(gain/2); literalBW1.893 remains a coarse existing parameter, not recovered exact target math.',
            'Cold Color0 numerical agreement supports identity when smoothed gain is exactly0; prior high-to-zero history remains nontransparent.'],
        'hypothesis':'BW1.893, known parameter-domain smoothing, float coefficient target/ramp32, zero-gain identity target, own first Color wake snap and float DFI/FMA. No rawColor-change reset or output fit.',
        'prior_rejection_context':'V4 float coefficient trial retained double signal state and inaccurate HPs. This joint hypothesis is new, not an unchanged revival.',
        'selection':'Retain original strict rate/cohort raw+settled RMS and raw-max gates; new independent complete plugin validation required.',
        'dependencies':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/trial_identified_hp1_v6.py',ROOT/'plugins/Fatstack/src/FastApproxMath.h',PAIR]},
        'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')}}
    (OUT/'DECLARATION.json').write_text(json.dumps(record,indent=2)+'\n')
    (OUT/'coefficient-state.cpp').write_text(COLOUR)


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['evaluate']:
        trial.OUT=OUT;trial.evaluate()
    else:raise SystemExit('Usage: trial_color_ramp_v6.py prepare|evaluate')
