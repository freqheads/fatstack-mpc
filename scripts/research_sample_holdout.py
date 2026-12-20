#!/usr/bin/env python3
"""Independent raw-sample regression probes, including idle and stereo dynamics."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = PROJECT / 'measurements/sample-accuracy-2026-12-14/holdout'
RATES = (44100, 48000, 96000)
SEED = 2026121501
DURATION = 4.25


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cases(rate, reference):
    settings = [('offgrid_low', .1325, .0675), ('offgrid_mid', .373, .431),
                ('offgrid_hot', .8275, .913), ('max_drive_flat', 1., 0.),
                ('flat_drive_max_color', 0., 1.), ('automated', .65, .31)]
    result=[]
    for name, fatness, color in settings:
        parameters = ({'0':fatness, '1':color, '2':.5} if reference else
                      {'Output':.8, 'Fatness':fatness, 'Color':color, 'Gain':.5})
        row={'name':name,'parameters':parameters}
        if name == 'automated':
            changes=[(.503, .29, .86, -9), (1.117, .93, .04, 9),
                     (2.003, .08, .67, 0), (3.309, .535, .225, -3)]
            row['events']=[]
            for seconds, f, c, gain in changes:
                mapping = ({'0':f,'1':c,'2':.5+gain/72} if reference else
                           {'Fatness':f,'Color':c,'Gain':.5+gain/48})
                row['events'].append({'frame':round(seconds*rate)+7, 'parameters':mapping})
        result.append(row)
    return result


def generate(root):
    root.mkdir(parents=True,exist_ok=True)
    for rate in RATES:
        directory=root/f'input-{rate}'
        if (directory/'manifest.json').exists():
            raise FileExistsError(f'{directory}: use a fresh output root')
        directory.mkdir(parents=True,exist_ok=True)
        count=round(DURATION*rate)+53
        time=np.arange(count)/rate
        rng=np.random.default_rng(SEED)
        taper=np.clip(np.minimum(time/.008,(DURATION-time)/.013),0,1)
        probes=[]

        def add(name, audio, description):
            audio=np.asarray(audio,dtype=np.float32)
            if audio.shape!=(count,2) or not np.isfinite(audio).all():
                raise ValueError(name)
            path=directory/(name+'.wav');wavfile.write(path,rate,audio)
            probes.append({'file':path.name,'description':description,'frames':count,
                           'peak':float(np.max(np.abs(audio))),'silent':bool(np.all(audio==0)),
                           'sha256':file_hash(path)})

        add('digital_silence',np.zeros((count,2)), 'Exact digital silence; excluded from audio aggregates.')

        impulses=np.zeros((count,2))
        positions=[17,96,257,round(.317*rate)+11,round(.683*rate)+29,
                   round(1.223*rate)+47,round(1.997*rate)+5,round(2.731*rate)+61,
                   round(3.619*rate)+31]
        for index,(position,amplitude) in enumerate(zip(positions,[2e-5,-7e-5,.003,-.07,.23,-.81,1.37,-2.2,.09])):
            impulses[position,index%2]=amplitude
            if index%3==2:impulses[position+3,1-index%2]=-amplitude*.37
        add('phase_and_level_impulses',impulses,
            'Sparse signed impulse ladder at non-block-aligned onsets, alternate channels, including overload.')

        # A strong right-channel key changes compression of a quiet left carrier.
        keyed=np.column_stack((.014*np.cos(2*np.pi*313*time),.009*np.sin(2*np.pi*719*time)))
        for index,onset in enumerate((.173,.491,.937,1.407,1.861,2.417,3.103,3.703)):
            age=time-onset;gate=(age>=0)&(age<.035)
            burst=np.exp(-np.maximum(age,0)*125)*gate
            channel=index%2
            keyed[:,channel]+=((-1)**index)*1.75*burst
        keyed*=taper[:,None]
        add('cross_channel_keyed_release',keyed,
            'Quiet independent carriers and alternating-channel strong signed keys test stereo detector linking/release.')

        # Independent AM at a near-Nyquist carrier and an inharmonic low carrier.
        envelope=.003+.39*(.5+.5*np.sin(2*np.pi*.73*time))**3
        left=envelope*np.cos(2*np.pi*(.467*rate)*time+.17*np.sin(2*np.pi*37*time))
        right=(.017+.21*(.5+.5*np.cos(2*np.pi*1.13*time))**2)*np.sin(2*np.pi*113*time)
        am=np.column_stack((left,right))*taper[:,None]
        add('nyquist_am_and_low_carrier',am,
            'Near-Nyquist FM/AM on left and independently modulated low carrier on right.')

        base=np.sin(2*np.pi*227*time)+.41*np.sin(2*np.pi*3571*time+.3)
        phase=np.column_stack((base,-base))*.16
        change=(time>=1.337)&(time<2.673)
        phase[change,1]=phase[change,0]*.23
        phase*=taper[:,None]
        add('polarity_and_stereo_balance',phase,
            'Opposite-polarity channels with abrupt unequal balance segment; no summing before analysis.')

        idle=np.zeros((count,2))
        for start,end,amplitude in ((.071,.19,.17),(.23,1.67,3e-6),(1.73,1.91,.11),
                                    (1.97,3.41,7.5e-6),(3.53,3.83,2.5e-5)):
            gate=(time>=start)&(time<end)
            idle[gate,0]=amplitude*np.sin(2*np.pi*887*time[gate]+.2)
            idle[gate,1]=amplitude*.31*np.cos(2*np.pi*127*time[gate])
        add('activity_idle_reentry',idle,
            'Active bursts, >1.4s subthreshold carriers, silent gaps, and re-entry test idle-stage behavior.')

        program=np.zeros((count,2))
        low_noise=signal.sosfilt(signal.butter(3,260,fs=rate,output='sos'),rng.standard_normal((count,2)),axis=0)
        high_noise=signal.sosfilt(signal.butter(3,3300,btype='highpass',fs=rate,output='sos'),rng.standard_normal((count,2)),axis=0)
        for index,onset in enumerate((.043,.367,.829,1.213,1.739,2.183,2.807,3.271,3.827)):
            age=np.maximum(time-onset,0);active=time>=onset
            fundamental=(73.4162,97.9989,130.8128,82.4069)[index%4]
            tonal=sum(np.sin(2*np.pi*fundamental*h*age+.13*h)/(h*h) for h in range(1,12))
            env=np.exp(-age*(8+index%3))*active*(1-np.exp(-age*900))
            program[:,0]+=.31*tonal*env
            program[:,1]+=.24*np.sin(2*np.pi*(fundamental*1.003)*age+.2)*env
            program+=(.8*low_noise+.07*high_noise)*(np.exp(-age*35)*active)[:,None]
        program*=taper[:,None]
        add('new_sparse_program',program,
            'New seeded sparse multiband/percussive/tonal sequence; procedural, not recorded music.')

        write_json(directory/'manifest.json',{'sample_rate':rate,'channels':2,'frames':count,
                    'seed':SEED,'duration':DURATION,'created_date_local':'2026-12-15',
                    'scope':'Previously unused files/scenarios and off-grid controls, frozen before candidate fitting.',
                    'files':probes})
        for role in ('reference','candidate'):
            write_json(root/f'plan-{role}-{rate}.json',{'cases':cases(rate,role=='reference')})
        print('Generated',len(probes),'holdout probes at',rate,flush=True)


def render(root,host,plugin,label,reference):
    if not label or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in label):
        raise ValueError('invalid label')
    binaries=[p for p in (plugin/'Contents/MacOS').iterdir() if p.is_file()]
    if len(binaries)!=1:raise ValueError('Expected one plugin executable')
    binary_hash=file_hash(binaries[0])
    for rate in RATES:
        inputs=json.loads((root/f'input-{rate}/manifest.json').read_text())['files']
        for item in inputs:
            if file_hash(root/f'input-{rate}'/item['file'])!=item['sha256']:
                raise ValueError('Input audio differs from the frozen generator manifest')
        out=root/f'{label}-{rate}'
        if out.exists():raise FileExistsError(out)
        out.mkdir(parents=True)
        plan=root/f'plan-{"reference" if reference else "candidate"}-{rate}.json'
        command=[str(host.resolve()),'--plugin',str(plugin.resolve()),'--input',str((root/f'input-{rate}').resolve()),
                 '--output',str(out.resolve()),'--plan',str(plan.resolve()),'--sample-rate',str(rate),'--block-size','128']
        with (root/f'{label}-{rate}.log').open('w') as log:
            subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
        entries=[]
        for case in sorted(out.iterdir()):
            manifest=json.loads((case/'manifest.json').read_text())
            files=sorted(case.glob('*.wav'))
            if len(files)!=7 or len(manifest['files'])!=7:raise ValueError('Incomplete render')
            if manifest['sample_rate']!=rate:raise ValueError('Rate mismatch')
            entries.extend({'file':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':file_hash(p)} for p in files)
        write_json(root/f'provenance-{label}-{rate}.json',{'plugin':str(plugin.resolve()),'binary_sha256':binary_hash,
                   'sample_rate':rate,'block_size':128,'warmup_cycles':0,'input_files':inputs,
                   'metadata_capture':'render_time','plan_sha256':file_hash(plan),'files':entries})
        print('Rendered',label,rate,len(entries),'files',flush=True)


def rms(x):return float(np.sqrt(np.mean(x*x)))
def db(x):return float(20*np.log10(max(float(x),1e-15)))


def same_parameters(actual,wanted):
    return (isinstance(actual,dict) and set(actual)==set(wanted)
            and all(np.isclose(actual[key],wanted[key],rtol=0,atol=1e-8) for key in wanted))


def summary(rows):
    if not rows:return {'cases':0}
    return {'cases':len(rows),'exact_equal':sum(x['exact_equal'] for x in rows),
            'within_1e_minus6':sum(x['within_1e_minus6'] for x in rows),
            'max_sample_error':max(x['max_sample_error'] for x in rows),
            'mean_raw_error_rms':float(np.mean([x['raw_error_rms'] for x in rows])),
            'median_relative_raw_error_db':float(np.median([x['relative_raw_error_db'] for x in rows])),
            'mean_absolute_level_error_db':float(np.mean([abs(x['signed_level_error_db']) for x in rows]))}


def analyze(root,label,reference_label,output):
    if output.exists():raise FileExistsError(output)
    rows=[];provenance_metadata_capture={}
    for rate in RATES:
        source_manifest=json.loads((root/f'input-{rate}/manifest.json').read_text())
        source_frames={x['file']:x['frames'] for x in source_manifest['files']}
        silent={x['file']:x['silent'] for x in source_manifest['files']}
        for item in source_manifest['files']:
            if file_hash(root/f'input-{rate}'/item['file'])!=item['sha256']:
                raise ValueError('Current input differs from frozen definitions')
        for render_label,reference in ((reference_label,True),(label,False)):
            provenance=json.loads((root/f'provenance-{render_label}-{rate}.json').read_text())
            provenance_metadata_capture[f'{render_label}-{rate}']=provenance.get('metadata_capture','unspecified')
            plan=root/f'plan-{"reference" if reference else "candidate"}-{rate}.json'
            if file_hash(plan)!=provenance['plan_sha256']:
                raise ValueError('Current render plan differs from captured provenance')
            if json.loads(plan.read_text())!={'cases':cases(rate,reference)}:
                raise ValueError('Render plan differs from frozen control definitions')
            if provenance['input_files']!=source_manifest['files']:
                raise ValueError('Render input metadata differs from frozen definitions')
            for record in provenance['files']:
                if file_hash(root/record['file'])!=record['sha256']:
                    raise ValueError('Rendered output checksum differs from captured provenance')
        reference_cases={x['name']:x for x in cases(rate,True)}
        for case in cases(rate,False):
            ref=root/f'{reference_label}-{rate}'/case['name'];candidate=root/f'{label}-{rate}'/case['name']
            rf={p.name:p for p in ref.glob('*.wav')};cf={p.name:p for p in candidate.glob('*.wav')}
            if set(rf)!=set(silent) or set(cf)!=set(silent):raise ValueError('Missing output files')
            for folder,expected in ((ref,reference_cases[case['name']]),(candidate,case)):
                manifest=json.loads((folder/'manifest.json').read_text())
                if manifest['sample_rate']!=rate or manifest['buffer_size']!=128 or manifest.get('warmup_cycles',0)!=0:
                    raise ValueError('Output processing metadata differs')
                if not same_parameters(manifest['normalized_parameters'],expected['parameters']):
                    raise ValueError('Output normalized parameter map differs')
                actual_events=manifest.get('automation_events',[]);wanted_events=expected.get('events',[])
                if [x['frame'] for x in actual_events]!=[x['frame'] for x in wanted_events]:
                    raise ValueError('Output event frames differ')
                if any(not same_parameters(actual['parameters'],wanted['parameters'])
                       for actual,wanted in zip(actual_events,wanted_events)):
                    raise ValueError('Output event parameter map differs')
                output_frames={x['file']:x['frames'] for x in manifest['files']}
                if len(output_frames)!=len(manifest['files']) or output_frames!=source_frames:
                    raise ValueError('Output frame metadata differs from frozen inputs')
            for name in sorted(rf):
                ra,a=wavfile.read(rf[name]);rb,b=wavfile.read(cf[name]);a=a.astype(float);b=b.astype(float)
                if (ra!=rate or rb!=rate or a.shape!=b.shape or a.shape!=(source_frames[name],2)
                    or not np.isfinite(a).all() or not np.isfinite(b).all()):raise ValueError(name)
                difference=b-a;maximum=float(np.max(abs(difference)));error=rms(difference)
                location=np.unravel_index(np.argmax(abs(difference)),difference.shape)
                rows.append({'sample_rate':rate,'case':case['name'],'probe':name,'silent_input':silent[name],
                             'frames':len(a),'max_sample_error':maximum,'max_error_frame':int(location[0]),
                             'max_error_channel':int(location[1]),'raw_error_rms':error,
                             'raw_error_rms_dbfs':db(error),'relative_raw_error_db':db(error/max(rms(a),1e-15)),
                             'signed_level_error_db':db(rms(b))-db(rms(a)),
                             'reference_peak':float(np.max(abs(a))),'candidate_peak':float(np.max(abs(b))),
                             'exact_equal':bool(np.array_equal(a,b)),'within_1e_minus6':maximum<=1e-6})
    audio=[x for x in rows if not x['silent_input']];silence=[x for x in rows if x['silent_input']]
    report={'candidate_label':label,'reference_label':reference_label,'comparison_scope':'Raw complete cold-start renders; no alignment, trimming, or gain normalization.',
            'tolerance_maximum_absolute_sample_error':1e-6,'sample_rates':list(RATES),
            'provenance_metadata_capture':provenance_metadata_capture,
            'all':summary(rows),'audio':summary(audio),'silence':summary(silence),
            'by_rate':{str(rate):summary([x for x in audio if x['sample_rate']==rate]) for rate in RATES},
            'by_probe':{name:summary([x for x in audio if x['probe']==name]) for name in sorted({x['probe'] for x in audio})},
            'by_case':{name:summary([x for x in audio if x['case']==name]) for name in sorted({x['case'] for x in audio})},
            'rows':rows}
    output.mkdir(parents=True)
    write_json(output/'results.json',report)
    with (output/'cases.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(rows)
    text=['# Independent sample-domain holdout','',report['comparison_scope'],'',
          f"Audio cases: {report['audio']['cases']}; tolerance passes: {report['audio']['within_1e_minus6']}; worst sample error: {report['audio']['max_sample_error']:.8g}.",
          f"Named digital-silence controls: {report['silence']['cases']}, reported separately.",'',
          '| Rate | Audio cases | Pass <=1e-6 | Maximum sample error | Mean raw RMS error | Median relative error, dB |',
          '|---|---:|---:|---:|---:|---:|']
    for rate in RATES:
        r=report['by_rate'][str(rate)]
        text.append(f"| {rate} | {r['cases']} | {r['within_1e_minus6']} | {r['max_sample_error']:.8g} | {r['mean_raw_error_rms']:.8g} | {r['median_relative_raw_error_db']:.3f} |")
    text+=['','The tolerance is numerical, not an audibility threshold. Failing cases remain failures regardless of aggregate level error.',
           'These files and off-grid controls were frozen before candidate fitting. If they are used to tune a model, they become regression data and another independent holdout is required.',
           'Procedural program material is not a blind listening test. Float noise and stage idle behavior are intentionally included, not gated away.',
           'Reference Gain uses the measured72dB normalized range; candidate gain uses its48dB normalized range. Neither output alignment nor fitted level correction is used.','']
    (output/'REPORT.md').write_text('\n'.join(text))
    print(json.dumps({k:report[k] for k in ('candidate_label','audio','silence','by_rate')},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=DEFAULT_ROOT)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('generate')
    renderer=sub.add_parser('render')
    renderer.add_argument('--host',type=Path,default=PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender')
    renderer.add_argument('--plugin',type=Path,required=True)
    renderer.add_argument('--label',required=True)
    renderer.add_argument('--reference-parameters',action='store_true')
    analysis=sub.add_parser('analyze')
    analysis.add_argument('--candidate-label',required=True)
    analysis.add_argument('--reference-label',default='reference')
    analysis.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    if a.command=='generate':generate(a.root)
    elif a.command=='render':render(a.root,a.host,a.plugin,a.label,a.reference_parameters)
    else:analyze(a.root,a.candidate_label,a.reference_label,a.output)


if __name__=='__main__':main()
