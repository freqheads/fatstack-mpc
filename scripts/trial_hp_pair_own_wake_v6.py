#!/usr/bin/env python3
"""Private full-processor integration of independent measured HP wake clocks."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from scipy.io import wavfile

import trial_identified_hp1_v6 as original_trial
import trial_identified_hp_pair_v6 as original_pair
import validate_idle_gate_regression_v5 as api

PROJECT=Path(__file__).resolve().parents[1]
OUT=PROJECT/'measurements/refinement-v6-2026-12-15/hp-pair-own-wake'
OLD=OUT.parent/'hp-pair-whole-path'
STARTUP=OUT.parent/'startup'
PARAMETERS={'Output':.8,'Fatness':0,'Color':0,'Gain':.5}

STAGE_COEFFICIENTS=r'''
                // The stage's own wake starts its measured coefficient ramp.
                // Prepare once, before either channel consumes this frame set.
                if(stage<2 && identifiedHpPair) {
                    float& b0=stage==0?measuredB0:measuredSecondB0;
                    float& a1=stage==0?measuredA1:measuredSecondA1;
                    float& a2=stage==0?measuredA2:measuredSecondA2;
                    for(int n=0;n<count;++n) {
                        p[n].hp[stage]={b0,-2.f*b0,b0,a1,a2};
                        if(awake && identifiedHpPair==1 && measuredHpPhase[stage]<32) {
                            if(stage==0) {
                                b0+=fatstackMath::fromBits(0x3cff7183);
                                a1+=fatstackMath::fromBits(0xbdfe5e50);
                                a2+=.00052487850189208984375f;
                            } else {
                                b0+=fatstackMath::fromBits(0x3cff2c09);
                                a1+=fatstackMath::fromBits(0xbdfe3b7e);
                                a2+=.000458776950836181640625f;
                            }
                            ++measuredHpPhase[stage];
                        }
                    }
                }
'''


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    old=json.loads((OLD/'DECLARATION.json').read_text())
    for name,digest in old['sources'].items():assert sha(OLD/name)==digest,name
    (OUT/'baseline.cpp').write_bytes((OLD/'baseline.cpp').read_bytes())
    (OUT/'hp_pair_global_public_gain.cpp').write_bytes((OLD/'hp_pair_public_gain.cpp').read_bytes())
    patches={}
    for suffix in ('keep_gain','public_gain'):
        source=(OLD/f'hp_pair_{suffix}.cpp').read_text()
        modified=source
        for old_block in (original_trial.COEFFICIENTS,original_pair.COEFFICIENTS):
            point=old_block.replace('identifiedHp1','identifiedHpPair')
            assert modified.count(point)==1
            modified=modified.replace(point,'')
        point='        idleGates = {};'
        assert modified.count(point)==1
        modified=modified.replace(point,'        measuredHpPhase[0]=measuredHpPhase[1]=0;\n'+point)
        point='    int identifiedHpPair=0;'
        assert modified.count(point)==1
        modified=modified.replace(point,'    int measuredHpPhase[2]={};\n'+point)
        point='                if(stage<2)hpAwake=hpAwake||awake;'
        assert modified.count(point)==1
        modified=modified.replace(point,point+'\n'+STAGE_COEFFICIENTS)
        # Independently validated kernel and all coefficient/reset constants
        # remain textually untouched; only their scheduling moves.
        assert modified.count(original_trial.FLOAT_METHOD)==1
        name=f'hp_pair_own_{suffix}.cpp'
        (OUT/name).write_text(modified)
        patch=''.join(difflib.unified_diff(source.splitlines(True),modified.splitlines(True),
            fromfile=str(OLD/f'hp_pair_{suffix}.cpp'),tofile=str(OUT/name)))
        (OUT/f'{suffix}-scheduling.patch').write_text(patch)
        patches[suffix]={'original_sha256':sha(OLD/f'hp_pair_{suffix}.cpp'),
            'new_sha256':sha(OUT/name),'measured_float_kernel_unchanged':True,
            'stage_coefficients_prepared_before_both_channels':True}
    dependencies=[Path(__file__),PROJECT/'scripts/trial_identified_hp1_v6.py',PROJECT/'scripts/trial_identified_hp_pair_v6.py',
        PROJECT/'scripts/validate_idle_gate_regression_v5.py',PROJECT/'plugins/Fatstack/src/FastApproxMath.h',
        STARTUP/'hp-stage-wake/existing-block1-discriminator.json',
        STARTUP/'hp44100-discriminator/HP1-FULL-MODEL-LOCK.json',
        STARTUP/'hp2-cold44100/CASCADE-MODEL-LOCK.json']
    dump(OUT/'DECLARATION.json',{'scope':'Private full-processor scheduling integration; independently measured kernels/constants unchanged. No product edits or fitting.',
        'baseline_sha256':original_trial.BASELINE_SHA,
        'models':['baseline','hp_pair_global_public_gain','hp_pair_own_keep_gain','hp_pair_own_public_gain'],
        'normalization_alternatives':old['normalization_alternatives'],
        'selection':old['selection'],'scheduling':'Prepare each HP stage after its own gate.begin. Advance only while that HP is awake; both channels share identical per-frame coefficients.48/96k coefficients constant. Original fallback rates unchanged.',
        'source_containment':patches,'sources':{p.name:sha(p) for p in OUT.glob('*.cpp')},
        'dependencies':{str(p.relative_to(PROJECT)):sha(p) for p in dependencies}})
    print('Prepared immutable independent-wake integration sources',flush=True)


def check_sources():
    lock=json.loads((OUT/'DECLARATION.json').read_text())
    for name,digest in lock['sources'].items():assert sha(OUT/name)==digest,name
    for name,digest in lock['dependencies'].items():assert sha(PROJECT/name)==digest,name
    return lock


def isolated_records():
    records=[]
    for family,source,reference in (
        ('HP1-44100',STARTUP/'hp44100-discriminator/full-model-unseen',STARTUP/'hp44100-discriminator/full-model-unseen-reference-b1/F0'),
        ('cascade-44100',STARTUP/'hp2-cold44100/fresh-input',STARTUP/'hp2-cold44100/fresh-reference/F0')):
        for path in sorted(source.glob('*.wav')):
            records.append({'family':family,'rate':44100,'block':1,'warmups':0,'input':path,'reference':reference/path.name})
    identified=OUT.parent/'hp-identification'
    for rate in (48000,96000):
        for family,stem,case,block,warmups in (
            ('HP1','hp1-isolation','F0_C0',1,0),('cascade','hp2-isolation','base',64,12)):
            source=identified/stem/'fresh'/f'input-{rate}'
            reference=identified/stem/'fresh'/f'reference-{rate}'/case
            for path in sorted(source.glob('*.wav')):
                records.append({'family':f'{family}-{rate}','rate':rate,'block':block,'warmups':warmups,'input':path,'reference':reference/path.name})
    assert len(records)==32
    return records


def verify():
    lock=check_sources()
    output=OUT/'isolated-verification.json'
    if output.exists():raise FileExistsError(output)
    labels=['hp_pair_global_public_gain','hp_pair_own_keep_gain','hp_pair_own_public_gain']
    sources={label:OUT/(label+'.cpp') for label in labels};wake=[];isolated=[]
    with tempfile.TemporaryDirectory(prefix='hp-own-wake-verify-') as td:
        renderers=api.compile_models(sources,td)
        for label,renderer in renderers.items():
            for onset in (0,1,30,31,32,62,63,64,65):
                source=STARTUP/'hp44100-discriminator/schedule'/f'cold_{onset:03}.wav'
                reference=STARTUP/'hp44100-discriminator/schedule-reference-b1/F0'/source.name
                _,x=wavfile.read(source);_,y=wavfile.read(reference)
                z=api.render_audio(renderer,x,44100,1,PARAMETERS)
                n=onset+1
                wake.append({'model':label,'onset':onset,'frame':n,'input_sha256':sha(source),'reference_sha256':sha(reference),
                    'first_hp2_exact_stereo_samples':int(np.count_nonzero(z[n]==y[n])),
                    'first_hp2_max_error':float(np.max(abs(z[n].astype(float)-y[n]))),
                    'complete_raw':api.metrics(z,y)})
            for record in isolated_records():
                sr,x=wavfile.read(record['input']);rr,y=wavfile.read(record['reference']);assert sr==rr==record['rate']
                # Replay exactly the reference host's 12 warmup cycles before
                # recording cycle13. Probe lengths are exact block multiples.
                assert record['warmups']==0 or len(x)%record['block']==0
                sequence=np.tile(x,(record['warmups']+1,1))
                z=api.render_audio(renderer,sequence,sr,record['block'],PARAMETERS)[-len(x):]
                isolated.append({'model':label,'family':record['family'],'rate':sr,'block':record['block'],
                    'warmup_cycles':record['warmups'],'probe':record['input'].name,
                    'input_sha256':sha(record['input']),'reference_sha256':sha(record['reference']),
                    'raw':api.metrics(z,y),'exact_samples':int(np.count_nonzero(z==y)),'samples_total':int(y.size),
                    'audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()})
    check_sources()
    dump(output,{'sources':lock['sources'],'scope':'Existing frozen isolated recordings through full processor, with the original reference warmups and complete recorded cycles. No new audio or fits.',
        'wake_samples':wake,'isolated_recordings':isolated})
    for label in labels:
        rr=[r for r in wake if r['model']==label]
        print(label,'first-wake exact',sum(r['first_hp2_exact_stereo_samples'] for r in rr),'/18',flush=True)
        for family in sorted({r['family'] for r in isolated}):
            ss=[r for r in isolated if r['model']==label and r['family']==family]
            print(family,'max',max(r['raw']['max_abs_error'] for r in ss),'exact',sum(r['exact_samples'] for r in ss),'/',sum(r['samples_total'] for r in ss),flush=True)


def evaluate():
    check_sources();original_trial.OUT=OUT;original_trial.evaluate();check_sources()


def containment():
    check_sources();results=json.loads((OUT/'results.json').read_text())
    rows=results['rows'];global_rows={api.key(r):r for r in rows['hp_pair_global_public_gain']}
    comparison=[]
    for row in rows['hp_pair_own_public_gain']:
        old=global_rows[api.key(row)]
        comparison.append({**api.describe(row),'silence':row['silence'],
            'audio_bytes_equal_global_phase':row['audio_sha256']==old['audio_sha256'],
            'global_raw':old['raw'],'own_raw':row['raw']})
    outside=[r for r in comparison if r['rate']!=44100]
    assert all(r['audio_bytes_equal_global_phase'] for r in outside)
    dump(OUT/'containment.json',{'scope':'Full-processor output containment versus frozen global-clock HP pair. Only44.1k ramp timing may change.',
        'outside44100_cases':len(outside),'all_outside44100_audio_bytes_unchanged':True,
        'changed_44100_cases':sum(not r['audio_bytes_equal_global_phase'] for r in comparison if r['rate']==44100),'rows':comparison})
    print('Outside44100 byte containment',len(outside),'passed; changed44100',sum(not r['audio_bytes_equal_global_phase'] for r in comparison if r['rate']==44100),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('prepare','verify','evaluate','containment'));a=p.parse_args()
    {'prepare':prepare,'verify':verify,'evaluate':evaluate,'containment':containment}[a.command]()


if __name__=='__main__':main()
