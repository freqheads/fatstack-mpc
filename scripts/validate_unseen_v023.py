#!/usr/bin/env python3
"""Frozen, genuinely new v0.2.3 comparison suite. Never fits or edits a model.

48 pairs per candidate: 36 procedural-audio cases and 12 named-zero cases.
Every comparison uses raw sample positions/levels and a 1e-6 absolute tolerance.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/sample-accuracy-2026-12-15/unseen-v023'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
PLUGINS={'reference':Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3'),
         'v022':ROOT/'dist/0.2.2/FATSTACK.vst3','v023':ROOT/'dist/0.2.3/FATSTACK.vst3'}
RATES=(44100,48000,96000)
SEED=2026121503
TOLERANCE=1e-6
SIGNALS=('random_phase_fullband','sparse_multiband','alternating_stereo_keys','zero')


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def tree(path):
    return {str(p.relative_to(path)):sha(p) for p in sorted(path.rglob('*')) if p.is_file()}


def generate():
    if (OUT/'frozen-before.json').exists():
        raise FileExistsError('Suite already frozen; this validator never overwrites or changes selected data.')
    OUT.mkdir(parents=True,exist_ok=True)
    definitions=[]
    for rate in RATES:
        rng=np.random.default_rng(np.random.SeedSequence([SEED,rate]));n=int(rate*2.4)+37;t=np.arange(n)/rate
        folder=OUT/f'input-{rate}';folder.mkdir()
        # Dense random-phase log coverage includes both specified endpoints.
        frequencies=np.geomspace(20.,.49*rate,193)
        full=np.zeros((n,2))
        for ch in range(2):
            phases=rng.uniform(-np.pi,np.pi,len(frequencies));weights=rng.uniform(.55,1.45,len(frequencies))
            for frequency,phase,weight in zip(frequencies,phases,weights):full[:,ch]+=weight*np.sin(2*np.pi*frequency*t+phase)
        full*=.32/np.max(abs(full));full*=np.minimum(t/.004,1.)[:,None]
        # Sparse bands have unrelated phases/weights and controlled level steps.
        candidates=np.array([20.,43.,97.,211.,487.,1123.,2591.,5981.,.31*rate,.43*rate,.49*rate])
        sparse=np.zeros((n,2))
        for ch in range(2):
            for frequency in candidates:
                sparse[:,ch]+=rng.uniform(.3,1.4)*np.sin(2*np.pi*frequency*t+rng.uniform(-np.pi,np.pi))
        sparse*=.39/np.max(abs(sparse))
        envelope=np.array([.08,.4,1.,.2,.75,.035,.9])[np.minimum((t/.35).astype(int),6)]
        sparse*=envelope[:,None]
        # One loud key alternates channel, with an independent quiet probe on the other.
        key=rng.normal(size=n);key=np.convolve(key,np.array([.55,.3,.15]),mode='same');key*=.29/np.max(abs(key))
        key+=.035*np.sin(2*np.pi*61*t+.27)
        quiet=.00031*np.sin(2*np.pi*2749*t+.63)
        swap=(np.floor(t/.271).astype(int)%2).astype(bool)
        keys=np.column_stack((np.where(swap,quiet,key),np.where(swap,key,quiet)))
        probes={'random_phase_fullband':full,'sparse_multiband':sparse,'alternating_stereo_keys':keys,'zero':np.zeros((n,2))}
        for name,audio in probes.items():wavfile.write(folder/f'{name}.wav',rate,audio.astype(np.float32))
        events=[(int(.47*rate)|1,{'fatness':.79,'color':.83,'gain_db':7.}),
                (int(1.13*rate)|1,{'fatness':.43,'color':.35,'gain_db':-7.}),
                (int(1.81*rate)|1,{'fatness':.92,'color':.66,'gain_db':2.5})]
        semantics=[{'name':'offgrid_C19','initial':{'fatness':.23,'color':.19,'gain_db':-3.5},'events':[]},
                   {'name':'offgrid_C63','initial':{'fatness':.61,'color':.63,'gain_db':4.5},'events':[]},
                   {'name':'offgrid_C92','initial':{'fatness':.87,'color':.92,'gain_db':-7.},'events':[]},
                   {'name':'odd_combined','initial':{'fatness':.27,'color':.12,'gain_db':-7.},
                    'events':[{'frame':frame,**values} for frame,values in events]}]
        for role in ('reference','candidate'):
            def mapping(values,initial=False):
                f,c,g=values['fatness'],values['color'],values['gain_db']
                return {'0':f,'1':c,'2':.5+g/72} if role=='reference' else {'Fatness':f,'Color':c,'Gain':.5+g/48,**({'Output':.8} if initial else {})}
            plan={'cases':[{'name':case['name'],'parameters':mapping(case['initial'],True),
                            'events':[{'frame':event['frame'],'parameters':mapping(event)} for event in case['events']]} for case in semantics]}
            write_json(OUT/f'plan-{role}-{rate}.json',plan)
        definitions.append({'rate':rate,'frames':n,'seconds':n/rate,'dense_frequencies_hz':frequencies.tolist(),
                            'sparse_frequencies_hz':candidates.tolist(),'cases':semantics})
    write_json(OUT/'suite-definition.json',{'seed':SEED,'signals':list(SIGNALS),'rates':definitions,
                                         'model_selection':'Frozen before any output is rendered; outputs are validation only.'})


def invariant_hashes():
    paths=[Path(__file__),HOST,ROOT/'desktop/OfflineRender.cpp',OUT/'suite-definition.json']
    paths+=list(OUT.glob('plan-*.json'))+list(OUT.glob('input-*/*.wav'))
    paths += [ROOT/f'dist/{version}/SOURCE-SHA256.json' for version in ('0.2.2','0.2.3')]
    return {'files':{str(p):sha(p) for p in sorted(paths)},'plugins':{role:{'path':str(path),'files':tree(path)} for role,path in PLUGINS.items()},
            'source_manifests':{version:json.loads((ROOT/f'dist/{version}/SOURCE-SHA256.json').read_text()) for version in ('0.2.2','0.2.3')}}


def render(role,rate):
    plan_role='reference' if role=='reference' else 'candidate'
    command=[str(HOST),'--plugin',str(PLUGINS[role]),'--input',str(OUT/f'input-{rate}'),
             '--output',str(OUT/f'{role}-{rate}'),'--plan',str(OUT/f'plan-{plan_role}-{rate}.json'),
             '--sample-rate',str(rate),'--block-size','128']
    completed=subprocess.run(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/f'render-{role}-{rate}.log').write_text(completed.stdout)
    if completed.returncode:raise RuntimeError(f'{role}/{rate} failed: {completed.stdout}')
    return {'role':role,'rate':rate,'command':command,'exit_code':completed.returncode}


def analyze():
    rows=[]
    for role in ('v022','v023'):
        for rate in RATES:
            cases=json.loads((OUT/f'plan-reference-{rate}.json').read_text())['cases']
            for case in cases:
                for signal in SIGNALS:
                    a_path=OUT/f'reference-{rate}'/case['name']/f'{signal}.wav';b_path=OUT/f'{role}-{rate}'/case['name']/f'{signal}.wav'
                    ar,a=wavfile.read(a_path);br,b=wavfile.read(b_path)
                    if ar!=rate or br!=rate or a.shape!=b.shape:raise ValueError(f'Sample layout mismatch: {b_path}')
                    a=a.astype(np.float64);b=b.astype(np.float64)
                    if not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError(f'Nonfinite output: {b_path}')
                    error=b-a;peak=float(np.max(abs(error)));rms=float(np.sqrt(np.mean(error*error)));ref_rms=float(np.sqrt(np.mean(a*a)))
                    relative=rms/ref_rms if ref_rms>0 else (0. if rms==0 else None)
                    location=np.unravel_index(np.argmax(abs(error)),error.shape)
                    rows.append({'candidate':role,'rate':rate,'case':case['name'],'signal':signal,'silence':signal=='zero',
                                 'frames':len(a),'samples':int(a.size),'max_abs_error':peak,'rmse':rms,'reference_rms':ref_rms,
                                 'relative_rms_error':relative,'relative_rms_error_db':float(20*np.log10(relative)) if relative and relative>0 else None,
                                 'samples_exceeding_tolerance':int(np.count_nonzero(abs(error)>TOLERANCE)),
                                 'tolerance':TOLERANCE,'passes':peak<=TOLERANCE,
                                 'worst_frame':int(location[0]),'worst_channel':int(location[1]),'worst_time_seconds':float(location[0]/rate),
                                 'reference_sha256':sha(a_path),'candidate_sha256':sha(b_path)})
    summary=[]
    for role in ('v022','v023'):
        for silence in (False,True):
            subset=[r for r in rows if r['candidate']==role and r['silence']==silence]
            assert len(subset)==(12 if silence else 36)
            relative=[r['relative_rms_error_db'] for r in subset if r['relative_rms_error_db'] is not None]
            summary.append({'candidate':role,'kind':'silence' if silence else 'audio','pairs':len(subset),
                            'passing_pairs':sum(r['passes'] for r in subset),'failing_pairs':sum(not r['passes'] for r in subset),
                            'max_abs_error':max(r['max_abs_error'] for r in subset),'mean_rmse':float(np.mean([r['rmse'] for r in subset])),
                            'median_relative_rms_error_db':float(np.median(relative)) if relative else None,
                            'samples_exceeding_tolerance':sum(r['samples_exceeding_tolerance'] for r in subset)})
    improvements=[]
    old={(r['rate'],r['case'],r['signal']):r for r in rows if r['candidate']=='v022'}
    for row in [r for r in rows if r['candidate']=='v023' and not r['silence']]:
        previous=old[row['rate'],row['case'],row['signal']]
        improvements.append({'rate':row['rate'],'case':row['case'],'signal':row['signal'],
                             'max_abs_error_before':previous['max_abs_error'],'max_abs_error_after':row['max_abs_error'],
                             'rmse_before':previous['rmse'],'rmse_after':row['rmse'],
                             'rmse_improved':row['rmse']<previous['rmse'],'max_improved':row['max_abs_error']<previous['max_abs_error']})
    report={'seed':SEED,'tolerance':TOLERANCE,'alignment':False,'level_fitting':False,'latency_compensation':False,
            'duration_limit_seconds':3,'fitting':'none; frozen models and new inputs/plans before first render',
            'summary':summary,'comparison':improvements,'rows':rows}
    write_json(OUT/'report.json',report)
    output_files=list(OUT.glob('reference-*/*/*.wav'))+list(OUT.glob('v02?-*/*/*.wav'))+list(OUT.glob('reference-*/*/manifest.json'))+list(OUT.glob('v02?-*/*/manifest.json'))
    write_json(OUT/'outputs-sha256.json',{str(p.relative_to(OUT)):sha(p) for p in sorted(output_files)})
    lines=['# Frozen unseen v0.2.3 validation','',
           'New seed2026121503; 48 reference pairs per candidate:36 audio and12 named-zero. All inputs and plans were frozen before rendering. No alignment, level fit, or model changes. Absolute sample tolerance1e-6.','',
           '| Candidate | Kind | Pass / pairs | Max sample error | Mean RMS error | Median relative RMS dB |',
           '|---|---|---:|---:|---:|---:|']
    for item in summary:
        db='—' if item['median_relative_rms_error_db'] is None else f"{item['median_relative_rms_error_db']:.3f}"
        lines.append(f"| {item['candidate']} | {item['kind']} | {item['passing_pairs']} / {item['pairs']} | {item['max_abs_error']:.9g} | {item['mean_rmse']:.9g} | {db} |")
    lines+=['',f"v0.2.3 improves RMS in{sum(r['rmse_improved'] for r in improvements)}/36 audio cases and maximum error in{sum(r['max_improved'] for r in improvements)}/36.",
            '', 'Every failing pair, its raw metrics, sample count above tolerance, worst sample position, and output hashes are recorded in `report.json`. Failures remain failures even when the newer version improves the error. Relative dB is null for exact-zero comparisons.',
            '', 'Signals cover20Hz through.49Fs with random-phase fullband, sparse multiband, and alternating stereo keys. Static Colors.19/.63/.92 and combined odd-frame Fatness/Color/Gain changes are new. Source manifests, plugin bundles, host, script, plans, inputs, and outputs have SHA256 records.']
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'summary':summary,'rms_improved_audio_pairs':sum(r['rmse_improved'] for r in improvements),'max_improved_audio_pairs':sum(r['max_improved'] for r in improvements)},indent=2))


def main():
    generate();before=invariant_hashes();write_json(OUT/'frozen-before.json',before)
    jobs=[(role,rate) for role in PLUGINS for rate in RATES]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        records=list(pool.map(lambda item:render(*item),jobs))
    after=invariant_hashes();write_json(OUT/'frozen-after.json',after)
    if before!=after:raise RuntimeError('Frozen source/plugin/input/plan hashes changed during validation; results invalidated.')
    write_json(OUT/'render-commands.json',records);analyze()


if __name__=='__main__':main()
