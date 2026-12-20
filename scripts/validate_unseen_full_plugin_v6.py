#!/usr/bin/env python3
"""Fresh, source-locked complete-plugin validation with no post-lock fitting."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from scipy.io import wavfile

import validate_idle_gate_regression_v5 as native

PROJECT=Path(__file__).resolve().parents[1]
OUT=PROJECT/'measurements/refinement-v6-2026-12-15/unseen-full-plugin'
HOST=PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
ORIGINAL=OUT.parent/'hp-pair-own-wake/hp_pair_own_public_gain.cpp'
ORIGINAL_SHA='431d5f4838e39edb8b8137c0a046578de25eb4c29bc081546eb34538cc753dca'
BASELINE_SHA='6fd286c1f4768fdfc87805a5164559564360b8c59b7d6a594540f39715e1b1ee'
SEED=2026121561
RATES=(44100,48000,96000)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def params(reference,fatness,color,gain):
    return {'0':fatness,'1':color,'2':.5+gain/72} if reference else {
        'Output':.8,'Fatness':fatness,'Color':color,'Gain':.5+gain/48}


def plans(rate,reference):
    cases=[]
    for name,f,c,g in [('F0_C0_G0',0,0,0),('F0_C11_Gneg7',0,.11,-7),
        ('F19_C27_Gpos7',.19,.27,7),('F47_C55_Gneg7',.47,.55,-7),
        ('F83_C88_Gpos7',.83,.88,7),('F100_C0_G0',1,0,0),('combined_events',.31,.11,-7)]:
        case={'name':name,'parameters':params(reference,f,c,g)}
        if name=='combined_events':
            positions=[1,31,63,64,65,round(.273*rate)+17,round(.631*rate)+29,round(1.117*rate)+3]
            controls=[(.67,.27,7),(.13,.55,-7),(.91,.88,7),(.04,.11,-7),
                (.53,.27,7),(.78,.55,-7),(.28,.88,7),(.06,.11,-7)]
            case['events']=[{'frame':n,'parameters':params(reference,*values)} for n,values in zip(positions,controls)]
        cases.append(case)
    return {'cases':cases}


def signals(rate):
    count=round(1.53*rate)+137;t=np.arange(count)/rate
    rng=np.random.default_rng(SEED+rate);n=np.arange(count)
    result={'digital_silence':np.zeros((count,2),np.float32)}
    noise=rng.standard_normal((count,2));noise/=np.max(abs(noise))
    scale=np.select([t<.19,t<.51,t<.79,t<1.11],[.00006,.018,.19,.48],default=.004)
    result['active_broadband']=noise*scale[:,None]
    bus=np.zeros((count,2),float)
    for index,start in enumerate((.0,.217,.481,.739,1.083,1.339)):
        u=np.maximum(t-start,0);mask=t>=start
        kick=.33*np.exp(-u/.071)*np.sin(2*np.pi*(47*u+150*.024*(1-np.exp(-u/.024)))+.19)
        snare=.12*np.exp(-u/.026)*(rng.standard_normal(count)-np.roll(rng.standard_normal(count),1))
        hat=.025*np.exp(-u/.011)*np.sin(2*np.pi*12347*t)*rng.standard_normal(count)
        bus[:,index%2]+=mask*(kick+snare+hat)
        bus[:,1-index%2]+=mask*(.61*kick-.29*snare+.71*hat)
    for index,f in enumerate((83,165,330,1217,6791,13903)):
        env=(.63+.37*np.sin(2*np.pi*(1.7+index*.13)*t+.4))*.035/(1+index*.3)
        bus[:,0]+=env*np.sin(2*np.pi*f*t+index*.41)
        bus[:,1]+=env*np.cos(2*np.pi*(f+index*.17)*t+.31)
    bus[:13]=0;result['program_synth_bus']=bus
    def chirp(start,end,duration,phase=0):
        ratio=np.log(end/start);return np.sin(2*np.pi*start*duration/ratio*(np.exp(ratio*t/duration)-1)+phase)
    quiet=np.column_stack((chirp(20,.475*rate,1.53,.37),chirp(.439*rate,31,1.53,.81)))*2.9e-4
    quiet[:17]=0;result['quiet_full_band_chirp']=quiet
    loud=np.column_stack((.46*chirp(17,.46*rate,1.53,.29),.37*chirp(.431*rate,23,1.53,.71)))
    loud[:45]=0;result['loud_full_band_chirp']=loud
    transient=np.zeros((count,2))
    for index,onset in enumerate((0,1,31,63,64,65,173,round(.219*rate)+11,round(1.337*rate)+7)):
        amp=(.31,-.57,.82,-.43,.27,-.65,.39,.71,-.58)[index]
        transient[onset]+=[amp,-amp*(.23+.07*(index%4))]
        u=np.maximum(t-onset/rate,0);mask=(n>=onset)&(u<.027)
        transient[:,index%2]+=mask*.13*np.exp(-u/.0067)*np.sin(2*np.pi*(311+index*137)*u+.31)
    result['transient_train']=transient
    low=np.zeros((count,2))
    for index,f in enumerate((20,33,59,701,1733,10007)):
        amp=.17/(1+index*.31);env=.7+.3*np.sin(2*np.pi*.91*t+index*.23)
        low[:,0]+=amp*env*np.sin(2*np.pi*f*t+.17*index)
        low[:,1]+=amp*.79*env*np.cos(2*np.pi*(f+.13)*t+.37*index)
    result['lowband_intermodulation']=low
    quiet_key=np.column_stack((1.9e-4*np.sin(2*np.pi*431*t+.4),1.3e-4*np.cos(2*np.pi*1381*t+.8)))
    asym=quiet_key.copy();loud_key=rng.standard_normal(count)*.043
    loud_key+=.18*np.sin(2*np.pi*61*t+.21)+.09*np.cos(2*np.pi*3371*t+.51)
    asym[t<.713,0]+=loud_key[t<.713];asym[t>=.713,1]+=loud_key[t>=.713]
    result['channel_asymmetry']=asym
    reentry=np.column_stack((2.8e-6*np.sin(2*np.pi*1291*t+.23),2.2e-6*np.cos(2*np.pi*5701*t+.61)))
    for start,stop,amp in ((.021,.047,.097),(1.301,1.349,.131)):
        mask=(t>=start)&(t<stop);fresh=rng.standard_normal((np.count_nonzero(mask),2));fresh/=max(1.,np.max(abs(fresh)))
        reentry[mask]+=amp*fresh
    result['threshold_idle_reentry']=reentry
    assert len(result)==9
    return {name:np.asarray(x,np.float32) for name,x in result.items()}


def prepare():
    if (OUT/'PREPARED.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True);inputs=[]
    for rate in RATES:
        for name,x in signals(rate).items():
            path=OUT/f'input-{rate}'/(name+'.wav')
            if path.exists():raise FileExistsError(path)
            path.parent.mkdir(parents=True,exist_ok=True);wavfile.write(path,rate,x)
            inputs.append({'file':str(path.relative_to(OUT)),'rate':rate,'frames':len(x),
                'role':'silence' if name=='digital_silence' else 'audio','peak':float(np.max(abs(x))),'sha256':sha(path)})
        for role in ('reference','native'):
            plan=plans(rate,role=='reference');dump(OUT/f'plan-{role}-{rate}.json',plan)
            dump(OUT/f'plan-{role}-odd-{rate}.json',{'cases':[plan['cases'][-1]]})
    dump(OUT/'PREPARED.json',{'seed':SEED,'rates':RATES,'input_files':inputs,
        'plans':{p.name:sha(p) for p in sorted(OUT.glob('plan-*.json'))},
        'main':{'block':128,'audio_cases':168,'separate_silence_controls':21},
        'odd_subset':{'blocks':[63,65],'audio_cases':48,'separate_silence_controls':6,
            'scope':'Reuses the main input waveforms; another host/event condition, not another independent input dataset.'},
        'primary_measurement':'Complete raw sample maximum/RMS; no alignment, latency correction, startup removal, level fitting or output normalization.',
        'acceptance':'Across main+odd audio recordings, require strict mean complete RMS improvement at every adopted rate44100/48000/96000 and no increase in overall complete sample maximum. Main-only results and every per-case/per-rate regression also retained. Silence separate.',
        'candidate_status':'No output may render before metadata206 source and all source/input/plan/host/reference hashes are frozen.'})
    print('Prepared27newinputsand12plans; noaudiooutputsrendered',flush=True)


def lock(candidate,expected):
    destination=OUT/'FROZEN-BEFORE.json'
    if destination.exists():raise FileExistsError(destination)
    assert sha(ORIGINAL)==ORIGINAL_SHA
    candidate=Path(candidate).resolve();assert sha(candidate)==expected
    original=ORIGINAL.read_text();provided=candidate.read_text()
    assert original.count('info.version = 205;')==1
    # The parent also added explanatory full-line comments. Verify all remaining
    # source bytes, rather than interpreting a comment change as DSP fitting.
    def without_comment_lines(text):
        return ''.join(line for line in text.splitlines(True) if not line.lstrip().startswith('//'))
    assert without_comment_lines(provided)==without_comment_lines(original.replace('info.version = 205;','info.version = 206;'))
    lineage=''.join(difflib.unified_diff(original.splitlines(True),provided.splitlines(True),
        fromfile=str(ORIGINAL),tofile=str(candidate)))
    (OUT/'candidate-lineage.patch').write_text(lineage)
    parent_lock=candidate.parent/'MODEL-LOCK.json'
    parent_record=json.loads(parent_lock.read_text());assert parent_record['source_sha256']==expected
    shutil.copy2(parent_lock,OUT/'CANDIDATE-MODEL-LOCK.json')
    baseline=OUT.parent/'hp-pair-own-wake/baseline.cpp';assert sha(baseline)==BASELINE_SHA
    shutil.copy2(candidate,OUT/'candidate-206.cpp');shutil.copy2(baseline,OUT/'baseline-205.cpp')
    frozen_host=OUT/'frozen-host/FatstackRender';frozen_host.parent.mkdir();shutil.copy2(HOST,frozen_host)
    # Compile both complete processors before locking output-producing artifacts.
    native.compile_models({'baseline':OUT/'baseline-205.cpp','candidate':OUT/'candidate-206.cpp'},OUT/'generated-native-build')
    prepared=json.loads((OUT/'PREPARED.json').read_text())
    files={str(OUT/r['file']):r['sha256'] for r in prepared['input_files']}
    files.update({str(OUT/name):digest for name,digest in prepared['plans'].items()})
    for path in (OUT/'PREPARED.json',OUT/'candidate-206.cpp',OUT/'baseline-205.cpp',OUT/'candidate-lineage.patch',
        OUT/'CANDIDATE-MODEL-LOCK.json',frozen_host,
        Path(__file__),PROJECT/'scripts/validate_idle_gate_regression_v5.py',PROJECT/'plugins/Fatstack/src/FastApproxMath.h',
        PROJECT.parent/'mpc-plugin-builder-sdk/framework/mpc_plugin.h'):
        files[str(path)]=sha(path)
    for path in sorted((OUT/'generated-native-build').rglob('*')):
        if path.is_file():files[str(path)]=sha(path)
    reference_binary=next((REFERENCE/'Contents/MacOS').iterdir());files[str(reference_binary)]=sha(reference_binary)
    assert all(sha(path)==digest for path,digest in files.items())
    dump(destination,{'seed':SEED,'candidate_original':str(candidate),'candidate_source_sha256':expected,
        'candidate_lineage':'Exact431d measured HP-pair own-wake public processing source, metadata205→206 plus explanatory full-line comments only; all remaining bytes verified equal.',
        'baseline_source_sha256':BASELINE_SHA,'reference_plugin':str(REFERENCE),'reference_binary':str(reference_binary),
        'frozen_host':str(frozen_host),'files':files,'acceptance':prepared['acceptance'],
        'prohibition':'No fitting or source/model changes after this lock. Any new model needs a separate suite.'})
    print('Lockedmetadata206,models,inputs,plans,hostandreferencebeforeoutputs',flush=True)


def check_lock():
    pin=json.loads((OUT/'FROZEN-BEFORE.json').read_text())
    for path,digest in pin['files'].items():assert sha(path)==digest,path
    return pin


def run_specs():
    result=[]
    for rate in RATES:
        result.append(('main',rate,128))
        for block in (63,65):result.append(('odd',rate,block))
    return result


def render_reference():
    pin=check_lock()
    def one(spec):
        suite,rate,block=spec;name=f'{suite}-{rate}-b{block}'
        destination=OUT/f'reference-{name}'
        if destination.exists():raise FileExistsError(destination)
        plan=OUT/f'plan-reference-{"odd-" if suite=="odd" else ""}{rate}.json'
        command=[pin['frozen_host'],'--plugin',str(REFERENCE),'--input',str(OUT/f'input-{rate}'),
            '--output',str(destination),'--plan',str(plan),'--sample-rate',str(rate),'--block-size',str(block)]
        with (OUT/f'reference-{name}.log').open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
        return {'name':name,'command':command,'outputs':{str(p.relative_to(OUT)):sha(p) for p in sorted(destination.rglob('*.wav'))}}
    with ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(one,run_specs()))
    check_lock();dump(OUT/'REFERENCE-PROVENANCE.json',{'frozen_before_sha256':sha(OUT/'FROZEN-BEFORE.json'),'runs':records})
    print('Rendered243referencefileswithfrozenhost',flush=True)


def render_native():
    check_lock();prepared=json.loads((OUT/'PREPARED.json').read_text());all_records=[]
    for label in ('baseline','candidate'):
        renderer=native.NativeRenderer(OUT/f'generated-native-build/{label}/render.dylib')
        for suite,rate,block in run_specs():
            plan=json.loads((OUT/f'plan-native-{"odd-" if suite=="odd" else ""}{rate}.json').read_text())
            for case in plan['cases']:
                folder=OUT/f'native-{label}-{suite}-{rate}-b{block}'/case['name'];folder.mkdir(parents=True,exist_ok=True)
                for record in [r for r in prepared['input_files'] if r['rate']==rate]:
                    source=OUT/record['file'];path=folder/source.name
                    if path.exists():raise FileExistsError(path)
                    _,x=wavfile.read(source)
                    z=native.render_audio(renderer,x,rate,block,case['parameters'],case.get('events',[]))
                    assert np.isfinite(z).all();wavfile.write(path,rate,z)
                    all_records.append({'model':label,'suite':suite,'rate':rate,'block':block,'case':case['name'],
                        'probe':source.name,'role':record['role'],'input':str(source.relative_to(OUT)),
                        'file':str(path.relative_to(OUT)),'sha256':sha(path),
                        'audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()})
    check_lock();dump(OUT/'NATIVE-PROVENANCE.json',{'frozen_before_sha256':sha(OUT/'FROZEN-BEFORE.json'),'records':all_records})
    print('Rendered486nativebaseline/candidatefiles',flush=True)


def evaluate():
    check_lock();frozen_sha=sha(OUT/'FROZEN-BEFORE.json')
    reference_pin=json.loads((OUT/'REFERENCE-PROVENANCE.json').read_text())
    native_pin=json.loads((OUT/'NATIVE-PROVENANCE.json').read_text())
    assert reference_pin['frozen_before_sha256']==native_pin['frozen_before_sha256']==frozen_sha
    for run in reference_pin['runs']:
        for path,digest in run['outputs'].items():assert sha(OUT/path)==digest,path
    records=native_pin['records']
    rows=[];lookup={}
    for r in records:
        path=OUT/r['file'];assert sha(path)==r['sha256']
        reference=OUT/f'reference-{r["suite"]}-{r["rate"]}-b{r["block"]}'/r['case']/r['probe']
        _,z=wavfile.read(path);_,y=wavfile.read(reference)
        key=(r['suite'],r['rate'],r['block'],r['case'],r['probe'])
        lookup.setdefault(key,{})[r['model']]={**r,'raw':native.metrics(z,y),'reference_sha256':sha(reference),
            'reference_peak':float(np.max(abs(y)))}
    for key,models in sorted(lookup.items()):
        baseline=models['baseline'];candidate=models['candidate'];b=baseline['raw'];c=candidate['raw']
        rows.append({k:baseline[k] for k in ('suite','rate','block','case','probe','role')}|{
            'baseline':b,'candidate':c,'rms_improved':c['rmse']<b['rmse'],'rms_regressed':c['rmse']>b['rmse'],
            'max_improved':c['max_abs_error']<b['max_abs_error'],'max_regressed':c['max_abs_error']>b['max_abs_error'],
            'max_increase_fs':c['max_abs_error']-b['max_abs_error'],'rms_increase_fs':c['rmse']-b['rmse'],
            'reference_sha256':baseline['reference_sha256'],'baseline_audio_sha256':baseline['audio_sha256'],
            'candidate_audio_sha256':candidate['audio_sha256']})
    summaries=[]
    for suite in ('main','odd','all'):
        for rate in (None,)+RATES:
            for role in ('audio','silence'):
                selected=[r for r in rows if (suite=='all' or r['suite']==suite) and(rate is None or r['rate']==rate) and r['role']==role]
                summary={'suite':suite,'rate':rate,'role':role,'cases':len(selected)}
                for model in ('baseline','candidate'):
                    summary[model]={'mean_rmse':float(np.mean([r[model]['rmse'] for r in selected])),
                        'max_abs_error':max(r[model]['max_abs_error'] for r in selected),
                        'passes_1e_6':sum(r[model]['passes_1e_minus6'] for r in selected)}
                for kind in ('rms','max'):
                    for direction in ('improved','regressed'):summary[kind+'_'+direction]=sum(r[kind+'_'+direction] for r in selected)
                summaries.append(summary)
    all_audio=[r for r in summaries if r['suite']=='all' and r['role']=='audio']
    by_rate=[r for r in all_audio if r['rate'] is not None];overall=next(r for r in all_audio if r['rate'] is None)
    accepted=all(r['candidate']['mean_rmse']<r['baseline']['mean_rmse'] for r in by_rate) and overall['candidate']['max_abs_error']<=overall['baseline']['max_abs_error']
    regressions=[r for r in rows if r['role']=='audio' and(r['rms_regressed'] or r['max_regressed'])]
    dump(OUT/'RESULTS.json',{'scope':'New complete full-processor comparison against actual reference; no fitting after source lock. All raw samples, startup and silence retained.',
        'frozen_before_sha256':sha(OUT/'FROZEN-BEFORE.json'),'seed':SEED,'acceptance_pass':accepted,
        'acceptance':json.loads((OUT/'PREPARED.json').read_text())['acceptance'],'summaries':summaries,'rows':rows,'strict_regressions':regressions})
    flat=[]
    for r in regressions:
        flat.append({k:r[k] for k in ('suite','rate','block','case','probe')}|{
            'baseline_rmse':r['baseline']['rmse'],'candidate_rmse':r['candidate']['rmse'],
            'rms_increase_fs':r['rms_increase_fs'],'baseline_max':r['baseline']['max_abs_error'],
            'candidate_max':r['candidate']['max_abs_error'],'max_increase_fs':r['max_increase_fs']})
    with (OUT/'strict-regressions.csv').open('w') as f:
        fields=['suite','rate','block','case','probe','baseline_rmse','candidate_rmse','rms_increase_fs','baseline_max','candidate_max','max_increase_fs']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(flat)
    check_lock();print('Acceptance',accepted,'strictregressions',len(regressions),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('prepare','lock','reference','native','evaluate'))
    parser.add_argument('--candidate',type=Path);parser.add_argument('--sha256');args=parser.parse_args()
    if args.command=='prepare':prepare()
    elif args.command=='lock':lock(args.candidate,args.sha256)
    elif args.command=='reference':render_reference()
    elif args.command=='native':render_native()
    else:evaluate()


if __name__=='__main__':main()
