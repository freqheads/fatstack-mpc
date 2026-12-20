#!/usr/bin/env python3
"""Read-only residual localization; no rendering, fitting or DSP source edits."""
import hashlib
import csv
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

import validate_unseen_full_plugin_v6 as dataset

PROJECT=dataset.PROJECT
SOURCE=dataset.OUT
OUT=SOURCE.parent/'residual-localization'
THRESHOLD=float.fromhex('0x1.4f8bp-17')
CEILING=.9885520935058594


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def requested(mapping):
    return {'Fatness_percent':mapping['Fatness']*100,'Color_percent':mapping['Color']*100,
        'Gain_dB':(mapping['Gain']-.5)*48}


def raw_reentries(x,rate):
    hot=np.max(abs(x),axis=1)>THRESHOLD
    starts=np.flatnonzero(hot & ~np.r_[False,hot[:-1]])
    result=[];previous=-1
    for start in starts:
        before=np.flatnonzero(hot[previous+1:start])
        last=previous+1+int(before[-1]) if len(before) else previous
        if int(start)-last-1>=rate:result.append(int(start))
        # The preceding active run ends just before the next start; searching
        # the full prefix below is simple for these short frozen recordings.
        previous=int(start)
    # A direct prefix last-hot witness also guards the first nonzero event.
    verified=[]
    for start in result:
        indices=np.flatnonzero(hot[:start]);last=int(indices[-1]) if len(indices) else -1
        if start-last-1>=rate:verified.append(start)
    return verified,hot


def window_stats(error,mask):
    selected=error[mask]
    if not len(selected):return {'samples':0,'sum_squared_error':0.,'max_abs_error':0.,'rmse':0.}
    energy=float(np.sum(selected*selected))
    return {'samples':int(selected.size),'sum_squared_error':energy,
        'max_abs_error':float(np.max(abs(selected))),'rmse':float(np.sqrt(energy/selected.size))}


def group_summary(rows,field):
    result=[]
    for value in sorted({r[field] for r in rows}):
        selected=[r for r in rows if r[field]==value]
        result.append({field:value,'cases':len(selected),'mean_complete_rmse':float(np.mean([r['raw']['rmse'] for r in selected])),
            'worst_sample':max(r['raw']['max_abs_error'] for r in selected),
            'maxima_in_first5ms':sum(r['max_location']['time_seconds']<.005 for r in selected),
            'maxima_in_first100ms':sum(r['max_location']['time_seconds']<.1 for r in selected),
            'maxima_within100ms_raw_reentry':sum(r['max_location']['raw_input_reentry_within100ms'] is not None for r in selected),
            'maxima_within20ms_later_event':sum(r['max_location']['later_event_within20ms'] for r in selected)})
    return result


def linear_witnesses():
    rows=[]
    for rate in (44100,48000,96000):
        for probe in ('quiet_full_band_chirp.wav','loud_full_band_chirp.wav','lowband_intermodulation.wav'):
            for case in ('F0_C0_G0','F0_C11_Gneg7','F100_C0_G0'):
                _,y=wavfile.read(SOURCE/f'reference-main-{rate}-b128/{case}/{probe}')
                _,z=wavfile.read(SOURCE/f'native-candidate-main-{rate}-b128/{case}/{probe}')
                error=z.astype(float)-y
                frame,channel=map(int,np.unravel_index(np.argmax(abs(error)),error.shape))
                rows.append({'rate':rate,'case':case,'probe':probe,'reference_peak':float(np.max(abs(y))),
                    'candidate_peak':float(np.max(abs(z))),'raw_max':float(np.max(abs(error))),
                    'max_time':frame/rate,'after500ms_max':float(np.max(abs(error[rate//2:]))),
                    'after500ms_rmse':float(np.sqrt(np.mean(error[rate//2:]**2)))})
    dump(OUT/'LINEAR-PATH-WITNESSES.json',{'scope':'Existing static Color/Gain and C0 controls only; no model changes or new renders.','rows':rows})


def main():
    if (OUT/'RESULTS.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True);pin=dataset.check_lock()
    assert pin['candidate_source_sha256']=='c6f67baa4009195b02f52ef749c23173df394e5e8076b35b53e7954ca5ac9167'
    original=json.loads((SOURCE/'RESULTS.json').read_text())
    native_pin=json.loads((SOURCE/'NATIVE-PROVENANCE.json').read_text())
    reference_pin=json.loads((SOURCE/'REFERENCE-PROVENANCE.json').read_text())
    native_hashes={r['file']:r['sha256'] for r in native_pin['records'] if r['model']=='candidate'}
    reference_hashes={path:digest for run in reference_pin['runs'] for path,digest in run['outputs'].items()}
    rows=[];pooled={};large_error_counts={};file_checks={}
    for record in original['rows']:
        if record['role']!='audio':continue
        suite,rate,block=record['suite'],record['rate'],record['block']
        tail=f'{suite}-{rate}-b{block}/{record["case"]}/{record["probe"]}'
        yp=SOURCE/('reference-'+tail);zp=SOURCE/('native-candidate-'+tail);xp=SOURCE/f'input-{rate}'/record['probe']
        assert sha(yp)==reference_hashes[str(yp.relative_to(SOURCE))]
        assert sha(zp)==native_hashes[str(zp.relative_to(SOURCE))]
        file_checks[str(yp)]=sha(yp);file_checks[str(zp)]=sha(zp);file_checks[str(xp)]=sha(xp)
        _,x=wavfile.read(xp);_,y=wavfile.read(yp);_,z=wavfile.read(zp)
        error=z.astype(float)-y
        assert float(np.max(abs(error)))==record['candidate']['max_abs_error']
        frame,channel=map(int,np.unravel_index(np.argmax(abs(error)),error.shape))
        plan=json.loads((SOURCE/f'plan-native-{rate}.json').read_text())
        case=next(c for c in plan['cases'] if c['name']==record['case']);events=case.get('events',[])
        earlier=[(i,e) for i,e in enumerate(events) if e['frame']<=frame]
        last_index,last_event=earlier[-1] if earlier else (None,None)
        later=[e['frame'] for e in events if e['frame']>round(.1*rate)]
        reentries,hot=raw_reentries(x,rate)
        hot_indices=np.flatnonzero(hot);first_hot=int(hot_indices[0]) if len(hot_indices) else None
        time=np.arange(len(x))/rate
        windows={
            'chronological_0_5ms':time<.005,
            'chronological_5_20ms':(time>=.005)&(time<.02),
            'chronological_20_100ms':(time>=.02)&(time<.1),
            'chronological_100_500ms':(time>=.1)&(time<.5),
            'chronological_after500ms':time>=.5,
        }
        later20=np.zeros(len(x),bool);later100=np.zeros(len(x),bool);reentry100=np.zeros(len(x),bool)
        for n in later:
            later20[n:min(len(x),n+round(.02*rate))]=True
            later100[n:min(len(x),n+round(.1*rate))]=True
        for n in reentries:reentry100[n:min(len(x),n+round(.1*rate))]=True
        windows.update({'later_event_within20ms':later20,'later_event_within100ms':later100,
            'raw_input_reentry_within100ms':reentry100,
            'post100ms_away_later_events_and_raw_reentry':(time>=.1)&~later100&~reentry100})
        metrics={name:window_stats(error,mask) for name,mask in windows.items()}
        reentry_witness=next((n for n in reentries if n<=frame<n+round(.1*rate)),None)
        event_requested=requested(last_event['parameters'] if last_event else case['parameters'])
        location={'frame':frame,'channel':channel,'time_seconds':frame/rate,
            'reference':float(y[frame,channel]),'candidate':float(z[frame,channel]),
            'input':x[frame].astype(float).tolist(),'first_raw_hot_frame':first_hot,
            'frames_after_first_raw_hot':frame-first_hot if first_hot is not None else None,
            'most_recent_event_index':last_index,'most_recent_event_frame':last_event['frame'] if last_event else None,
            'seconds_after_last_event':(frame-last_event['frame'])/rate if last_event else None,
            'requested_controls_at_maximum':event_requested,
            'later_event_within20ms':bool(later20[frame]),'raw_input_reentry_within100ms':reentry_witness,
            'reference_near_hard_ceiling':abs(abs(float(y[frame,channel]))-CEILING)<=1e-6,
            'candidate_near_hard_ceiling':abs(abs(float(z[frame,channel]))-CEILING)<=1e-6}
        family=('combined_events' if events else 'static_F0_C0_G0' if record['case']=='F0_C0_G0'
            else 'static_F100_C0_G0' if record['case']=='F100_C0_G0' else 'static_Color_and_Gain')
        row={k:record[k] for k in ('suite','rate','block','case','probe')}
        row.update({'settings_family':family,'raw':record['candidate'],'baseline_raw':record['baseline'],
            'max_location':location,'raw_input_reentry_frames':reentries,'windows':metrics})
        rows.append(row)
        for label in (suite,'all'):
            for name,values in metrics.items():
                key=(label,name);acc=pooled.setdefault(key,{'samples':0,'sum_squared_error':0.,'max_abs_error':0.})
                acc['samples']+=values['samples'];acc['sum_squared_error']+=values['sum_squared_error'];acc['max_abs_error']=max(acc['max_abs_error'],values['max_abs_error'])
            for threshold in (1e-4,.001,.01,.05,.1):
                mask=abs(error)>threshold;key=(label,threshold)
                acc=large_error_counts.setdefault(key,{'samples':0,'first5ms':0,'first20ms':0,'first100ms':0,'later_event20ms':0,'raw_reentry100ms':0})
                acc['samples']+=int(np.count_nonzero(mask));acc['first5ms']+=int(np.count_nonzero(mask[time<.005]))
                acc['first20ms']+=int(np.count_nonzero(mask[time<.02]));acc['first100ms']+=int(np.count_nonzero(mask[time<.1]))
                acc['later_event20ms']+=int(np.count_nonzero(mask[later20]));acc['raw_reentry100ms']+=int(np.count_nonzero(mask[reentry100]))
    pooled_rows=[]
    for (suite,window),values in pooled.items():
        pooled_rows.append({'suite':suite,'window':window,**values,
            'rmse':float(np.sqrt(values['sum_squared_error']/max(1,values['samples'])))})
    large_rows=[{'suite':suite,'absolute_error_threshold':threshold,**v} for (suite,threshold),v in large_error_counts.items()]
    summaries={}
    for suite in ('main','odd'):
        selected=[r for r in rows if r['suite']==suite]
        summaries[suite]={field:group_summary(selected,field) for field in ('case','probe','settings_family','rate')}
    dataset.check_lock()
    result={'scope':'Read-only diagnostics of complete frozen c6f candidate/reference audio. No fit, new rendering, model edit or acceptance-score alteration.',
        'candidate_source_sha256':pin['candidate_source_sha256'],'primary_frozen_before_sha256':sha(SOURCE/'FROZEN-BEFORE.json'),
        'input_results_sha256':sha(SOURCE/'RESULTS.json'),'summaries':summaries,'pooled_window_metrics':pooled_rows,
        'large_error_sample_counts':large_rows,'rows':rows,
        'limitations':['Event and reentry diagnostic windows overlap; chronological windows partition time.',
            'Raw-input reentry after≥1s belowfloor is a proxy; stage-specific wake times are not observed here.',
            'Joint Color/Gain/Fatness automation cannot uniquely attribute residuals to Color, compression, Gain or limiter.',
            'Odd cases reuse main waveforms and should not be counted as an independent dataset.']}
    dump(OUT/'RESULTS.json',result);dump(OUT/'INPUT-HASH-AUDIT.json',{'files':file_checks,'mismatches':[]});linear_witnesses()
    with (OUT/'main-maxima.csv').open('w') as f:
        fields=['rate','case','probe','max_abs_error','rmse','frame','channel','time_seconds',
            'most_recent_event_frame','seconds_after_last_event','raw_input_reentry_within100ms']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in sorted([r for r in rows if r['suite']=='main'],key=lambda r:r['raw']['max_abs_error'],reverse=True):
            writer.writerow({**{k:row[k] for k in ('rate','case','probe')},
                'max_abs_error':row['raw']['max_abs_error'],'rmse':row['raw']['rmse'],
                **{k:row['max_location'][k] for k in fields[5:]}})
    print('Localized',len(rows),'fullaudio comparisons;',len(file_checks),'input/output hashes checked',flush=True)


if __name__=='__main__':main()
