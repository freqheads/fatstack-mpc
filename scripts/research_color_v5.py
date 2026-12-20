#!/usr/bin/env python3
"""Long paired-pulse Color endpoint measurements; reference audio only."""
import argparse
import ctypes
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from scipy.signal import chirp, lfilter


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/color'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATE=96000
SEED=2026121517
PULSE=.0625
EVENT=38400
GAP_BEGIN=96000
ONSET=144000
TAIL=32768
NOISE_FRAMES=72064
FRESH=OUT/'heldout-seed2026121518'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def plan():
    return {'cases':[{'name':name,'parameters':{'0':0.,'1':initial,'2':.5},
        'events':[{'frame':EVENT,'parameters':{'1':final}}]}
        for name,initial,final in [('static',.04,.04),('repeat',.04,.04),('up',0.,.04),
                                   ('down',.86,.04),('baseline',0.,0.)]]}


def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    folder=OUT/'input-96000'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir()
    frames=ONSET+TAIL+NOISE_FRAMES
    rng=np.random.default_rng(SEED)
    noise=rng.normal(size=(frames,2));noise*=.08/np.max(abs(noise))
    gap=noise.copy();gap[GAP_BEGIN:ONSET+TAIL]=0
    for family,a in [('gap',gap),('continuous',noise)]:
        wavfile.write(folder/f'{family}-no-pulse.wav',RATE,a.astype(np.float32))
        pulse=a.copy();pulse[ONSET]+=(PULSE,-.75*PULSE)
        wavfile.write(folder/f'{family}-pulse.wav',RATE,pulse.astype(np.float32))
    manifest={'seed':SEED,'sample_rate':RATE,'frames':frames,'event_frame':EVENT,
        'gap_begin_frame':GAP_BEGIN,'pulse_frame':ONSET,'pulse_amplitudes':[PULSE,-.75*PULSE],
        'clean_tail_frames':TAIL,'clean_tail_seconds':TAIL/RATE,'noise_begin_frame':ONSET+TAIL,
        'paired_no_pulse_zero_interval_seconds':(ONSET+TAIL-GAP_BEGIN)/RATE,
        'noise_frames':NOISE_FRAMES,'files':{p.name:sha(p) for p in folder.glob('*.wav')},
        'scope':'Fresh procedural input. No coefficient structure selected; later noise excluded from initial impulse identification.'}
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OUT/'plan-reference.json').write_text(json.dumps(plan(),indent=2)+'\n')


def render():
    destination=OUT/'reference-96000'
    if destination.exists():raise FileExistsError(destination)
    subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(OUT/'input-96000'),
        '--output',str(destination),'--plan',str(OUT/'plan-reference.json'),
        '--sample-rate',str(RATE),'--block-size','128'],check=True)


def metrics(a,b):
    e=a-b
    return {'maximum_absolute_sample_error':float(np.max(abs(e))),
        'rms_error':float(np.sqrt(np.mean(e*e))),
        'relative_rms_error_db':float(20*np.log10(max(np.linalg.norm(e),1e-30)/max(np.linalg.norm(b),1e-30))),
        'bitwise_equal':bool(np.array_equal(a,b))}


def read_reference():
    manifest=json.loads((OUT/'input-96000/manifest.json').read_text())
    if json.loads((OUT/'plan-reference.json').read_text())!=plan():raise ValueError('Plan changed')
    for name,digest in manifest['files'].items():
        if sha(OUT/'input-96000'/name)!=digest:raise ValueError('Input changed')
    arrays={};hashes={}
    for case in plan()['cases']:
        folder=OUT/'reference-96000'/case['name']
        meta=json.loads((folder/'manifest.json').read_text())
        if meta['sample_rate']!=RATE or meta['buffer_size']!=128:raise ValueError('Reference format metadata')
        if meta['normalized_parameters']!=case['parameters'] or meta['automation_events']!=case['events']:
            raise ValueError('Reference control metadata')
        for name in manifest['files']:
            p=folder/name;rate,a=wavfile.read(p)
            if rate!=RATE or a.dtype!=np.float32 or a.shape!=(manifest['frames'],2) or not np.isfinite(a).all():
                raise ValueError(p)
            arrays[case['name'],name]=a.astype(float);hashes[str(p.relative_to(ROOT))]=sha(p)
    return arrays,hashes,manifest


def analyze():
    arrays,hashes,manifest=read_reference();rows=[];feed=[]
    windows={'before_pulse':(ONSET-128,ONSET),'first128':(ONSET,ONSET+128),
        'first4096':(ONSET,ONSET+4096),'late_clean_tail':(ONSET+4096,ONSET+16384),
        'first200ms_noise':(ONSET+TAIL,ONSET+TAIL+19200),
        'last200ms_noise':(manifest['frames']-19200,manifest['frames'])}
    for family in ('gap','continuous'):
        base=arrays['baseline',family+'-pulse.wav']-arrays['baseline',family+'-no-pulse.wav']
        for history in ('static','repeat','up','down'):
            pulse=arrays[history,family+'-pulse.wav'];nopulse=arrays[history,family+'-no-pulse.wav']
            feed.append({'family':family,'history':history,'pulse_increment':(pulse-nopulse)[ONSET].tolist(),
                'baseline_increment':base[ONSET].tolist(),'b0_ratio':((pulse-nopulse)[ONSET]/base[ONSET]).tolist()})
            if history=='static':continue
            static=arrays['static',family+'-pulse.wav']
            for label,(begin,end) in windows.items():
                rows.append({'family':family,'history':history,'window':label,'begin':begin,'end':end,
                             **metrics(pulse[begin:end],static[begin:end])})
    report={'scope':'Reference-only long paired-pulse/continuous-noise controls. No coefficient fitting, '
        'alignment, or output normalization. Differential feedthrough is diagnostic; primary waveform '
        'metrics retain actual sample positions and levels.',
        'source_sha256':sha(Path(__file__).resolve()),'plan_sha256':sha(OUT/'plan-reference.json'),
        'input_manifest':manifest,'reference_sha256':hashes,
        'reference_peak':max(float(np.max(abs(a))) for a in arrays.values()),'rows':rows,'feedthrough':feed}
    (OUT/'measurement-results.json').write_text(json.dumps(report,indent=2)+'\n')
    for x in rows:
        if x['history'] in ('up','down') and x['window'] in ('before_pulse','first4096','last200ms_noise'):
            print(json.dumps(x),flush=True)
    print(json.dumps(feed,indent=2),flush=True)


def nominal():
    library=ROOT/'measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/libportable.dylib'
    lib=ctypes.CDLL(str(library));f=lib.portable_pow;f.argtypes=[ctypes.c_float,ctypes.c_float];f.restype=ctypes.c_float
    fc=float(np.float32(np.float32(40)+np.float32(6680)*np.float32(f(.04,3.219))))
    gs=float(np.float32(np.float32(8)*np.float32(.04)))
    w=2*np.pi*fc/RATE;A=10**(gs/40);alpha=np.sin(w)*np.sinh(np.log(2)/2*1.893*w/np.sin(w));s=1/(1+alpha/A)
    return np.array([(1+alpha*A)*s,-2*np.cos(w)*s,(1-alpha*A)*s,-2*np.cos(w)*s,(1-alpha/A)*s])


def coefficients(p,generic=False):
    d,dc,g,r=p[:4]/np.array([1000,1e6,1000,1e6])
    a1=-2+d+dc;a2=1-d
    return np.array([1+g,a1+(p[4]/1e6 if generic else 0),a2-g+r,a1,a2])


def stability(c):
    poles=np.roots(np.r_[1,c[3:]])
    margins=[1+c[3]+c[4],1-c[3]+c[4],1-abs(c[4])]
    return {'jury_margins':[float(v) for v in margins],
        'maximum_pole_radius':float(max(abs(poles))),'strictly_stable':bool(min(margins)>0)}


def identify():
    """Four bounded pulse-only fits and81-point paired float lattices."""
    if (OUT/'model-freeze.json').exists():raise FileExistsError('Models already frozen; do not refit')
    arrays,hashes,manifest=read_reference();base=nominal();training=8192
    initial=np.array([(1-base[4])*1000,(1+base[3]+base[4])*1e6,(base[0]-1)*1000,0.])
    x=(arrays['baseline','gap-pulse.wav']-arrays['baseline','gap-no-pulse.wav'])[ONSET:ONSET+TAIL]
    rows=[];models=[]
    for history in ('static','down'):
        y=(arrays[history,'gap-pulse.wav']-arrays[history,'gap-no-pulse.wav'])[ONSET:ONSET+TAIL]
        models.append({'history':history,'model':'nominal','coefficients':base.tolist(),'stability':stability(base)})
        for generic in (False,True):
            p0=np.r_[initial,0.] if generic else initial.copy()
            def predict(p):
                c=coefficients(p,generic)
                return lfilter(c[:3],np.r_[1,c[3:]],x,axis=0)
            def residual(p):return (predict(p)[:training]-y[:training]).ravel()
            def jacobian(p):
                c=coefficients(p,generic);a=np.r_[1,c[3:]];v=lfilter(c[:3],a,x,axis=0)
                x1=np.vstack((np.zeros((1,2)),x[:-1]));x2=np.vstack((np.zeros((2,2)),x[:-2]))
                y1=np.vstack((np.zeros((1,2)),v[:-1]));y2=np.vstack((np.zeros((2,2)),v[:-2]))
                forcing=[(x1-x2-y1+y2)/1000,(x1-y1)/1e6,(x-x2)/1000,x2/1e6]
                if generic:forcing.append(x1/1e6)
                return np.column_stack([lfilter([1],a,f,axis=0)[:training].ravel() for f in forcing])
            lower=[.1,.1,-1,-10]+([-10] if generic else [])
            upper=[10,100,1,10]+([10] if generic else [])
            fit=least_squares(residual,p0,jac=jacobian,x_scale='jac',bounds=(lower,upper),
                max_nfev=200,ftol=1e-14,xtol=1e-14,gtol=1e-14)
            c=coefficients(fit.x,generic);predicted=predict(fit.x)
            label='generic_double' if generic else 'paired_double'
            row={'history':history,'model':label,'parameters':fit.x.tolist(),'coefficients':c.tolist(),
                'optimizer_evaluations':fit.nfev,'optimizer_status':fit.status,'optimizer_message':fit.message,
                'training_first8192':metrics(predicted[:training],y[:training]),
                'pulse_tail_excluded_from_fit':metrics(predicted[training:],y[training:]),
                'entire_clean_pulse':metrics(predicted,y),'stability':stability(c),
                'nearest_float_coefficients':c.astype(np.float32).astype(float).tolist(),
                'distance_from_nearest_float_in_ulp':((c-c.astype(np.float32).astype(float))/np.abs(np.spacing(c.astype(np.float32)))).tolist()}
            rows.append(row);models.append({'history':history,'model':label,'coefficients':c.tolist(),'stability':stability(c)})
            if not generic:
                values=[]
                for k in (0,2,3,4):
                    center=np.float32(c[k]);values.append([np.nextafter(center,np.float32(-np.inf)),center,
                                                          np.nextafter(center,np.float32(np.inf))])
                grid=[];rejected=0
                for b0,b2,a1,a2 in itertools.product(*values):
                    q=np.array([b0,a1,b2,a1,a2],float)
                    if not stability(q)['strictly_stable']:rejected+=1;continue
                    predicted=lfilter(q[:3],np.r_[1,q[3:]],x,axis=0)
                    score=metrics(predicted[:training],y[:training])
                    grid.append((score['maximum_absolute_sample_error'],score['rms_error'],q,predicted))
                grid.sort(key=lambda v:(v[0],v[1]));_,_,q,predicted=grid[0]
                row={'history':history,'model':'paired_float_lattice','coefficients':q.tolist(),
                    'declared_lattice_points':81,'stable_lattice_points':len(grid),'rejected_unstable':rejected,
                    'selection':'lexicographic raw maximum then RMS on first8192 pulse samples only',
                    'training_first8192':metrics(predicted[:training],y[:training]),
                    'pulse_tail_excluded_from_fit':metrics(predicted[training:],y[training:]),
                    'entire_clean_pulse':metrics(predicted,y),'stability':stability(q)}
                rows.append(row);models.append({'history':history,'model':'paired_float_lattice',
                                               'coefficients':q.tolist(),'stability':stability(q)})
    report={'scope':'Pulse-only endpoint identification at96k, Color.04. Two histories x paired/generic '
        'biquad structures =4 bounded continuous fits. Two81-point nearest-float paired lattices. '
        'No target law, rejected ramp, output alignment, or external gain normalization. Subsequent '
        'noise and continuous-background responses excluded from parameter fitting/selection. '
        'Reference Color0 differential output is independently rounded input, not an exact internal node.',
        'training_samples':training,'clean_tail_samples':TAIL,'models':models,'fits':rows,
        'source_sha256':sha(Path(__file__).resolve()),'input_manifest':manifest,'reference_sha256':hashes}
    (OUT/'identification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)


def freeze():
    destination=OUT/'model-freeze.json'
    if destination.exists():raise FileExistsError(destination)
    models=json.loads((OUT/'identification.json').read_text())
    if any(not m['stability']['strictly_stable'] for m in models['models']):raise ValueError('Unstable endpoint')
    snapshot=OUT/'frozen-identification-source.py';snapshot.write_bytes(Path(__file__).resolve().read_bytes())
    record={'scope':'Endpoint models frozen before their first noise prediction and before generating '
        'fresh heldout seed2026121518. All8 conditional model/history rows retained, including nominal '
        'controls.96k/Color.04 endpoint models are not a general production algorithm.',
        'identification_sha256':sha(OUT/'identification.json'),'source_snapshot_sha256':sha(snapshot),
        'models':models['models'],'training_reference_sha256':models['reference_sha256'],
        'planned_heldout_seed':2026121518}
    destination.write_text(json.dumps(record,indent=2)+'\n')
    print('Frozen models:',len(record['models']),flush=True)


def diagnose():
    frozen=json.loads((OUT/'model-freeze.json').read_text());arrays,_,manifest=read_reference();rows=[]
    for m in frozen['models']:
        history=m['history'];c=np.array(m['coefficients'])
        source=arrays['baseline','gap-pulse.wav'][GAP_BEGIN:]
        predicted=lfilter(c[:3],np.r_[1,c[3:]],source,axis=0)
        actual=arrays[history,'gap-pulse.wav'][GAP_BEGIN:]
        for label,begin,end in [('entire_postgap',ONSET,manifest['frames']),
            ('clean_pulse',ONSET,ONSET+TAIL),('first200ms_noise',ONSET+TAIL,ONSET+TAIL+19200),
            ('last200ms_noise',manifest['frames']-19200,manifest['frames'])]:
            rows.append({'history':history,'model':m['model'],'window':label,
                **metrics(predicted[begin-GAP_BEGIN:end-GAP_BEGIN],actual[begin-GAP_BEGIN:end-GAP_BEGIN])})
        x=(arrays['baseline','continuous-pulse.wav']-arrays['baseline','continuous-no-pulse.wav'])[ONSET:ONSET+TAIL]
        y=(arrays[history,'continuous-pulse.wav']-arrays[history,'continuous-no-pulse.wav'])[ONSET:ONSET+TAIL]
        predicted=lfilter(c[:3],np.r_[1,c[3:]],x,axis=0)
        rows.append({'history':history,'model':m['model'],'window':'continuous_background_differential_tail',
                     **metrics(predicted,y)})
    report={'scope':'Frozen conditional endpoint models; diagnostic predictions on the post-pulse '
        'noise/background segments excluded from identification. This is the original measurement '
        'seed, not fresh heldout validation. No models changed from these errors.',
        'model_freeze_sha256':sha(OUT/'model-freeze.json'),'rows':rows}
    (OUT/'diagnostic-predictions.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)


def fresh_prepare():
    frozen=json.loads((OUT/'model-freeze.json').read_text())
    if sha(OUT/'identification.json')!=frozen['identification_sha256']:raise ValueError('Frozen identification changed')
    if FRESH.exists():raise FileExistsError(FRESH)
    FRESH.mkdir();folder=FRESH/'input';folder.mkdir()
    seed=frozen['planned_heldout_seed'];frames=ONSET+TAIL+NOISE_FRAMES
    rng=np.random.default_rng(seed);noise=rng.normal(size=(frames,2));noise*=.12/np.max(abs(noise))
    t=np.arange(NOISE_FRAMES)/RATE
    for ch,phase in enumerate((23,117)):
        noise[ONSET+TAIL:,ch]+=.025*chirp(t,23.7,t[-1],.477*RATE,method='logarithmic',phi=phase)
    noise[-480:]*=np.linspace(1,0,480)[:,None]
    gap=noise.copy();gap[GAP_BEGIN:ONSET+TAIL]=0
    amplitudes=(.1875,-.109375)
    for family,a in [('gap',gap),('continuous',noise)]:
        wavfile.write(folder/f'{family}-no-pulse.wav',RATE,a.astype(np.float32))
        pulse=a.copy();pulse[ONSET]+=amplitudes
        wavfile.write(folder/f'{family}-pulse.wav',RATE,pulse.astype(np.float32))
    manifest={'seed':seed,'sample_rate':RATE,'frames':frames,'event_frame':EVENT,'gap_begin_frame':GAP_BEGIN,
        'pulse_frame':ONSET,'pulse_amplitudes':amplitudes,'clean_tail_frames':TAIL,
        'noise_begin_frame':ONSET+TAIL,'source':'New white noise plus23.7Hz..0.477Fs chirp after pulse tail',
        'control_scope':'Same conditional96k/.04 endpoint histories; different signal seed and pulse/channel amplitudes.',
        'files':{p.name:sha(p) for p in folder.glob('*.wav')}}
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (FRESH/'plan-reference.json').write_text(json.dumps(plan(),indent=2)+'\n')
    snapshot=FRESH/'frozen-validation-source.py';snapshot.write_bytes(Path(__file__).resolve().read_bytes())
    before={'scope':'Frozen endpoint coefficients precede fresh input generation. No refitting from heldout outputs.',
        'model_freeze_sha256':sha(OUT/'model-freeze.json'),'identification_sha256':sha(OUT/'identification.json'),
        'source_sha256':sha(snapshot),'plan_sha256':sha(FRESH/'plan-reference.json'),
        'manifest_sha256':sha(folder/'manifest.json'),'inputs':manifest['files'],
        'host_sha256':sha(HOST),'reference_binaries':{str(p):sha(p) for p in (REFERENCE/'Contents/MacOS').iterdir() if p.is_file()},
        'history_model_mapping':{'static':'static','repeat':'static','up':'static','down':'down'}}
    (FRESH/'frozen-before.json').write_text(json.dumps(before,indent=2)+'\n')


def check_fresh_freeze():
    before=json.loads((FRESH/'frozen-before.json').read_text())
    if sha(OUT/'model-freeze.json')!=before['model_freeze_sha256']:raise ValueError('Frozen model changed')
    if sha(OUT/'identification.json')!=before['identification_sha256']:raise ValueError('Frozen identification changed')
    if sha(FRESH/'frozen-validation-source.py')!=before['source_sha256']:raise ValueError('Source snapshot changed')
    if sha(FRESH/'plan-reference.json')!=before['plan_sha256']:raise ValueError('Fresh plan changed')
    if sha(FRESH/'input/manifest.json')!=before['manifest_sha256']:raise ValueError('Fresh manifest changed')
    for name,digest in before['inputs'].items():
        if sha(FRESH/'input'/name)!=digest:raise ValueError('Fresh input changed')
    if sha(HOST)!=before['host_sha256']:raise ValueError('Host changed')
    for name,digest in before['reference_binaries'].items():
        if sha(Path(name))!=digest:raise ValueError('Reference binary changed')
    return before


def fresh_render():
    before=check_fresh_freeze();destination=FRESH/'reference'
    if destination.exists():raise FileExistsError(destination)
    subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(FRESH/'input'),
        '--output',str(destination),'--plan',str(FRESH/'plan-reference.json'),
        '--sample-rate',str(RATE),'--block-size','128'],check=True)
    after=check_fresh_freeze()
    if before!=after:raise ValueError('Freeze changed while rendering')
    (FRESH/'frozen-after.json').write_text(json.dumps(after,indent=2)+'\n')


def fresh_analyze():
    before=check_fresh_freeze()
    if json.loads((FRESH/'frozen-after.json').read_text())!=before:raise ValueError('Render freeze mismatch')
    manifest=json.loads((FRESH/'input/manifest.json').read_text());arrays={};hashes={}
    for case in plan()['cases']:
        folder=FRESH/'reference'/case['name'];meta=json.loads((folder/'manifest.json').read_text())
        if meta['sample_rate']!=RATE or meta['buffer_size']!=128 or meta['normalized_parameters']!=case['parameters']:
            raise ValueError('Fresh reference metadata')
        if meta['automation_events']!=case['events']:raise ValueError('Fresh events')
        for name in manifest['files']:
            p=folder/name;rate,a=wavfile.read(p)
            if rate!=RATE or a.dtype!=np.float32 or a.shape!=(manifest['frames'],2) or not np.isfinite(a).all():raise ValueError(p)
            arrays[case['name'],name]=a.astype(float);hashes[str(p.relative_to(ROOT))]=sha(p)
    frozen=json.loads((OUT/'model-freeze.json').read_text());rows=[]
    for history in ('static','up','down'):
        endpoint=before['history_model_mapping'][history]
        for m in [v for v in frozen['models'] if v['history']==endpoint]:
            c=np.array(m['coefficients'])
            for family in ('gap','continuous'):
                begin=GAP_BEGIN if family=='gap' else 0
                x=arrays['baseline',family+'-pulse.wav'][begin:]
                predicted=lfilter(c[:3],np.r_[1,c[3:]],x,axis=0)
                actual=arrays[history,family+'-pulse.wav'][begin:]
                for label,start,end in [('entire_endpoint',ONSET,manifest['frames']),('clean_pulse',ONSET,ONSET+TAIL),
                    ('first200ms_noise',ONSET+TAIL,ONSET+TAIL+19200),
                    ('last200ms_noise',manifest['frames']-19200,manifest['frames'])]:
                    rows.append({'history':history,'endpoint_model':endpoint,'model':m['model'],'family':family,
                        'window':label,'begin':start,'end':end,
                        **metrics(predicted[start-begin:end-begin],actual[start-begin:end-begin])})
    summaries=[]
    for family,label,model in itertools.product(('gap','continuous'),('entire_endpoint','clean_pulse','last200ms_noise'),
                                               ('nominal','paired_double','paired_float_lattice','generic_double')):
        selected=[r for r in rows if r['family']==family and r['window']==label and r['model']==model]
        summaries.append({'family':family,'window':label,'model':model,'history_cases':len(selected),
            'maximum_absolute_sample_error':max(r['maximum_absolute_sample_error'] for r in selected),
            'mean_history_rms_error':float(np.mean([r['rms_error'] for r in selected])),
            'passing_histories_at_1e_minus6':sum(r['maximum_absolute_sample_error']<=1e-6 for r in selected)})
    lookup={(r['history'],r['family'],r['window']):r for r in rows if r['model']=='nominal'}
    for r in rows:
        if r['model']!='nominal':
            old=lookup[r['history'],r['family'],r['window']]
            r['maximum_improved_vs_nominal']=r['maximum_absolute_sample_error']<old['maximum_absolute_sample_error']
            r['rms_improved_vs_nominal']=r['rms_error']<old['rms_error']
    report={'scope':'Fresh seed2026121518 after coefficient/source freeze, changed pulse/channel amplitudes, '
        'same conditional96k/.04 histories. Actual reference-C0 audio is the isolated model input, not '
        'an exact internal node or a full-plugin implementation. Gap predictions start from zero at '
        'gap begin and are scored from the real pulse onset. Continuous predictions use fixed endpoint '
        'coefficients from file start and score only the late endpoint region. No output normalization, '
        'alignment, model changes, or fits from these results. Static/up histories share an endpoint and '
        'are not independent random trials. Full original cold recordings are not claimed reconstructed.',
        'frozen_before_equals_after':True,'model_freeze_sha256':before['model_freeze_sha256'],
        'manifest':manifest,'reference_sha256':hashes,'reference_peak':max(float(np.max(abs(a))) for a in arrays.values()),
        'summaries':summaries,'rows':rows,'regressions':[r for r in rows if r['model']!='nominal' and
            (not r['maximum_improved_vs_nominal'] or not r['rms_improved_vs_nominal'])]}
    (FRESH/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summaries,indent=2),flush=True)


def provenance():
    snapshot=OUT/'source-snapshot.py';snapshot.write_bytes(Path(__file__).resolve().read_bytes())
    public=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
    helper=ROOT/'measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers'
    files=[Path(__file__).resolve(),public,helper/'portable.c',helper/'libportable.dylib']
    files+=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='provenance.json'
                  and p.suffix in ('.py','.cpp','.json','.md','.wav'))
    record={'scope':'Post-run source/artifact content hashes; heldout frozen-before/after records separately '
        'attest model/input/host/reference stability during validation. No proprietary inspection beyond audio/metadata and hashes.',
        'files':{str(p.relative_to(ROOT)):sha(p) for p in dict.fromkeys(files)}}
    (OUT/'provenance.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Provenance files:',len(record['files']),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('generate','render','analyze','identify','freeze','diagnose','fresh-prepare','fresh-render','fresh-analyze','provenance'):
        p.add_argument('--'+flag,action='store_true')
    a=p.parse_args()
    if a.generate:generate()
    if a.render:render()
    if a.analyze:analyze()
    if a.identify:identify()
    if a.freeze:freeze()
    if a.diagnose:diagnose()
    if a.fresh_prepare:fresh_prepare()
    if a.fresh_render:fresh_render()
    if a.fresh_analyze:fresh_analyze()
    if a.provenance:provenance()


if __name__=='__main__':main()
