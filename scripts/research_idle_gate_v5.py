#!/usr/bin/env python3
"""Private stage-gate hypothesis; never modifies the production processor."""
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'measurements/refinement-v5-2026-12-15/idle/gate-trial'
DATA = OUT.parent
SOURCE_SHA = '8de1be7ed587027b1a3bdaaaf58b375cc8b8641b9a28ba2f8c24ce0529b8c056'

GATE = r'''
struct IdleGate {
    bool awake = false;
    uint64_t quiet = 0;
    static bool hot(const double* a, const double* b, int count) {
        for (int n=0; n<count; ++n)
            if (std::max(std::abs(a[n]),std::abs(b[n])) >= 1e-5) return true;
        return false;
    }
    bool begin(const double* a,const double* b,int count) {
        if (hot(a,b,count)) { awake=true; quiet=0; }
        return awake;
    }
    void end(const double* a,const double* b,const double* c,const double* d,int count,double rate) {
        if (!awake) return;
        if (hot(a,b,count) || hot(c,d,count)) quiet=0;
        else quiet+=static_cast<uint64_t>(count);
        if (quiet >= static_cast<uint64_t>(rate)) awake=false;
    }
};
'''

PROCESS = r'''
    void process(mpc::ProcessContext& context) override {
        if (context.numInputs < 1 || context.numOutputs < 1) return;
        const double fatness=std::clamp(value(1)*.01,0.0,1.0);
        const double color=std::clamp(value(2)*.01,0.0,1.0);
        const double targetFrequency=colorFrequency(color), targetColorGain=8*color;
        const double targetInputGain=value(3), targetOutput=db(value(0));
        const float targetMakeupDb=1.f+39.f*static_cast<float>(fatness);
        const float targetKnee=.9f+.1f*static_cast<float>(color);
        const float targetThreshold=static_cast<float>(db(-34*fatness));
        struct Controls {
            double inGain, fatGain, rawMakeup, outGain;
            float threshold,knee;
            Coefficients hp[2],eq;
        };
        for (int offset=0;offset<context.numFrames;offset+=64) {
            const int count=std::min(64,context.numFrames-offset);
            double a[2][64]={},b[2][64]={}; Controls p[64];
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n) {
                const double x=context.inputs[ch<context.numInputs?ch:0][offset+n];
                a[ch][n]=std::isfinite(x)?x:0;
            }
            const bool newActivation=!activated && IdleGate::hot(a[0],a[1],count);
            if(newActivation) { activated=true;startupPhase=highpassStartup?0:33; }
            for(int n=0;n<count;++n) {
                makeupDbState=smoothFloat(makeupDbState,targetMakeupDb,controlDecay);
                kneeState=smoothFloat(kneeState,targetKnee,controlDecay);
                colorFrequencyState=smoothFloat(colorFrequencyState,static_cast<float>(targetFrequency),controlDecay);
                colorGainState=smoothFloat(colorGainState,static_cast<float>(targetColorGain),controlDecay);
                inputGainState=smoothFloat(inputGainState,static_cast<float>(targetInputGain),controlDecay);
                thresholdState=smoothFloat(thresholdState,targetThreshold,controlDecay);
                outputGain+=smooth*(targetOutput-outputGain);
                if((frameCount&31u)==0) {
                    colorStart=colorEnd;
                    colorEnd=colorFilter(sampleRate,colorFrequencyState,colorGainState);
                }
                if(newActivation && n==0)
                    colorStart=colorEnd=colorFilter(sampleRate,colorFrequencyState,colorGainState);
                p[n].eq=interpolate(colorStart,colorEnd,double(frameCount&31u)/32);
                for(int k=0;k<2;++k) {
                    p[n].hp[k]=highpassTarget[k];
                    if(highpassStartup && (!activated || startupPhase<=32))
                        p[n].hp[k]=interpolate(highpassInitial,highpassTarget[k],
                                             activated?std::min(startupPhase/32.,1.):0.);
                }
                if(activated && startupPhase<=32)++startupPhase;
                p[n].inGain=fatstackMath::decibels(inputGainState);
                p[n].rawMakeup=fatstackMath::decibels(makeupDbState);
                p[n].fatGain=p[n].rawMakeup/double(fatstackMath::decibels(1.f));
                p[n].outGain=outputGain;p[n].threshold=thresholdState;p[n].knee=kneeState;
                ++frameCount;
            }
            bool hpAwake=false;
            for(int stage=0;stage<3;++stage) {
                const bool wasAwake=idleGates[stage].awake;
                const bool awake=idleGates[stage].begin(a[0],a[1],count);
                if(stage<2)hpAwake=hpAwake||awake;
                if(awake && !wasAwake && IDLE_RESET)
                    for(auto& channel:filters)channel[stage].reset();
                for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n) {
                    filters[ch][stage].c=stage<2?p[n].hp[stage]:p[n].eq;
                    b[ch][n]=awake?filters[ch][stage].process(a[ch][n]):a[ch][n];
                }
                idleGates[stage].end(a[0],a[1],b[0],b[1],count,sampleRate);
                for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            }
            const bool gainAwake=idleGates[3].begin(a[0],a[1],count);
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=gainAwake?a[ch][n]*p[n].inGain:a[ch][n];
            idleGates[3].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            const bool compAwake=idleGates[4].begin(a[0],a[1],count);
            for(int n=0;n<count;++n) {
                const double linear=hpAwake?linearGain:double(fatstackMath::decibels(1.f))*limiterUnityGain;
                const double level=std::max(std::abs(a[0][n]),std::abs(a[1][n]))*linear;
                envelope+=(level>envelope?attack:release)*(level-envelope);
                const double ratio=envelope/(p[n].threshold*detectorNormalization);
                const double reduction=activated && ratio>1
                    ?fatstackMath::pow(static_cast<float>(std::min(ratio,double(std::numeric_limits<float>::max()))),-.9f):1;
                for(int ch=0;ch<2;++ch)
                    b[ch][n]=compAwake?a[ch][n]*linear*reduction*p[n].fatGain/limiterUnityGain:a[ch][n];
            }
            idleGates[4].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            const bool limitAwake=idleGates[5].begin(a[0],a[1],count);
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=limitAwake?tables.limit(a[ch][n]*limiterUnityGain,p[n].knee):a[ch][n];
            idleGates[5].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<std::min(context.numOutputs,2);++ch)for(int n=0;n<count;++n)
                context.outputs[ch][offset+n]=static_cast<float>(b[ch][n]*p[n].outGain);
        }
    }
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    current = (ROOT/'plugins/Fatstack/src/Fatstack.cpp').read_bytes()
    assert hashlib.sha256(current).hexdigest() == SOURCE_SHA
    (OUT/'baseline.cpp').write_bytes(current)
    source = current.decode()
    start = source.index('    void process(mpc::ProcessContext& context) override {')
    end = source.index('\nprivate:', start)
    sources = {'baseline': OUT/'baseline.cpp'}
    for reset in (0,1):
        proto = source[:start] + PROCESS + source[end:]
        proto = proto.replace('class Fatstack : public mpc::Plugin {', GATE+'\nclass Fatstack : public mpc::Plugin {')
        proto = proto.replace('        envelope = 0; thresholdState = 1.f;',
                              '        idleGates = {};\n        envelope = 0; thresholdState = 1.f;')
        proto = proto.replace('    const Tables& tables;', '    std::array<IdleGate,6> idleGates{};\n    const Tables& tables;')
        path=OUT/f'gate_reset{reset}.cpp'
        path.write_text(f'#define IDLE_RESET {reset}\n'+proto)
        sources[f'reset{reset}']=path
    spec=importlib.util.spec_from_file_location('hpv4', ROOT/'scripts/research_hp_startup_v4.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    settings=json.loads((DATA/'plan-candidate.json').read_text())['cases']
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-idlegates-v5-') as temp:
        apis=helper.compile_helpers(sources,temp)
        for rate in (44100,96000):
            for case in settings:
                v=case['parameters'];fat=v['Fatness']*100;color=v['Color']*100;gain=(v['Gain']-.5)*48
                for inp in sorted((DATA/f'input-{rate}').glob('*.wav')):
                    _, x=wavfile.read(inp);x=np.ascontiguousarray(x)
                    _, target=wavfile.read(DATA/f'reference-{rate}'/case['name']/inp.name)
                    _, built=wavfile.read(DATA/f'candidate-{rate}'/case['name']/inp.name)
                    for label,api in apis.items():
                        z=np.empty_like(x);api(len(x),x,z,fat,color,gain,128,rate)
                        e=z.astype(float)-target
                        row={'rate':rate,'case':case['name'],'probe':inp.name,'model':label,
                             'max_abs_error':float(np.max(abs(e))),'rmse':float(np.sqrt(np.mean(e*e))),
                             'pass_1e_6':bool(np.max(abs(e))<=1e-6),
                             'after2s_max':float(np.max(abs(e[2*rate:])))}
                        if label=='baseline':row['native_vs_frozen_vst_max']=float(np.max(abs(z.astype(float)-built)))
                        rows.append(row)
    summaries={}
    for label in sources:
        selected=[r for r in rows if r['model']==label and r['probe']!='silence.wav']
        summaries[label]={'cases':len(selected),'passing_1e_6':sum(r['pass_1e_6'] for r in selected),
            'mean_rmse':float(np.mean([r['rmse'] for r in selected])),
            'maximum_sample_error':max(r['max_abs_error'] for r in selected),
            'after2s_mean_max':float(np.mean([r['after2s_max'] for r in selected]))}
    report={'scope':'Private grouped-stage gate hypothesis. Not production; no fitted delay/gain.',
        'source_sha256':SOURCE_SHA,'scripts_and_sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [Path(__file__),*sources.values()]},'summaries':summaries,'rows':rows}
    (OUT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summaries,indent=2))
    print('native baseline versus frozen VST max',max(r.get('native_vs_frozen_vst_max',0) for r in rows))


if __name__=='__main__':
    main()
