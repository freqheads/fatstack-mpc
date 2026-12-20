#!/usr/bin/env python3
"""Derive, freeze and independently validate an isolated44.1 kHz HP cascade."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

import research_hp2_cold_discriminator_v6 as experiment
ROOT=experiment.ROOT
RATE=experiment.RATE
FRAMES=experiment.FRAMES
THRESHOLD=experiment.THRESHOLD
sha=experiment.sha
write=experiment.write
bits=experiment.bits


def compile_model():
    library=ROOT/'generated-local-cascade.dylib'
    command=['clang++','-std=c++17','-O3','-shared','-dynamiclib','-isystem',
        '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        '-Wl,-exported_symbol,_renderHPCascade',str(ROOT/'HP-cascade-model.cpp'),'-o',str(library)]
    subprocess.run(command,check=True)
    return command,library


def model_api():
    api=ctypes.CDLL(str(ROOT/'generated-local-cascade.dylib')).renderHPCascade
    array=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    api.argtypes=[ctypes.c_int,array,array]
    def render(x):
        x=np.ascontiguousarray(x,np.float32);out=np.empty_like(x);api(len(x),x,out);return out
    return render


def derive():
    U=[];Y=[]
    for j in range(41):
        positive=np.load(ROOT/f'impulse_{j:02}_positive-predicted-hp1.npy').astype(float)
        negative=np.load(ROOT/f'impulse_{j:02}_negative-predicted-hp1.npy').astype(float)
        yp=wavfile.read(ROOT/f'probe-reference/F0/impulse_{j:02}_positive.wav')[1][:,0].astype(float)
        yn=wavfile.read(ROOT/f'probe-reference/F0/impulse_{j:02}_negative.wav')[1][:,0].astype(float)
        U.append((positive-negative)/2);Y.append((yp-yn)/2)
    U=np.stack(U,axis=1);Y=np.stack(Y,axis=1)
    rows=[];coeff=[]
    for n in range(41):
        u1=U[n-1] if n else np.zeros(41);u2=U[n-2] if n>1 else np.zeros(41)
        y1=Y[n-1] if n else np.zeros(41);y2=Y[n-2] if n>1 else np.zeros(41)
        design=np.column_stack((U[n]-2*u1+u2,-y1,-y2))
        c,_,rank,_=np.linalg.lstsq(design,Y[n],rcond=None)
        rows.append({'phase':n,'b0':float(c[0]),'a1':float(c[1]),'a2':float(c[2]),'rank':int(rank),
            'condition_number':float(np.linalg.cond(design)) if rank==3 else None,
            'maximum_equation_residual':float(np.max(abs(Y[n]-design@c)))})
        coeff.append(c)
    coeff=np.array(coeff)
    searches={}
    for k,startbits in ((0,0x38529c89),(1,0x3ffd47f6)):
        ix=np.arange(4,33);seed=np.float32(np.polyfit(ix,coeff[ix,k],1)[0]);candidates=[]
        for delta in range(-64,65):
            inc=bits(int(seed.view(np.uint32))+delta);value=bits(startbits);curve=[]
            for n in range(41):
                curve.append(value)
                if n<32:value=np.float32(value+inc)
            curve=np.array(curve);r=(curve[ix].astype(float)-coeff[ix,k])/abs(np.spacing(curve[ix]))
            candidates.append({'step_bits':f'0x{int(inc.view(np.uint32)):08x}',
                'mean_squared_float_ulp_residual':float(np.mean(r*r)),
                'maximum_float_ulp_residual':float(np.max(abs(r))),
                'held_endpoint_bits':f'0x{int(curve[32].view(np.uint32)):08x}'})
        searches['b0' if k==0 else 'a1']={'seed_bits':f'0x{int(seed.view(np.uint32)):08x}',
            'step_neighborhood_ulp':[-64,64], 'top10':sorted(candidates,key=lambda r:r['mean_squared_float_ulp_residual'])[:10]}
    a2inc=round((coeff[32,2]-float(bits(0x3f7a9d15)))/32/(2.0**-24))
    # Score the bounded neighborhood on complete existing guard recordings.
    guard_data=[(np.load(ROOT/f'guard-{name}-predicted-hp1.npy'),
        wavfile.read(ROOT/f'guard-reference/F0/{name}.wav')[1][:,1]) for name in ('boundary','power2')]
    candidates=[]
    for db in range(-2,3):
        for da in range(-2,3):
            for di in range(-1,2):
                maximum=0.;exact=0
                for source,target in guard_data:
                    b,a=bits(0x38529c89),bits(0x3ffd47f6);state=(np.float32(0),)*4;predicted=[]
                    for n,x in enumerate(source):
                        value,state=experiment.step(x,state,(b,a,bits(0x3f7a9d15+min(n,32)*(a2inc+di))))
                        predicted.append(value)
                        if n<32:b=np.float32(b+bits(0x3cff2c09+db));a=np.float32(a+bits(0xbdfe3b7e+da))
                    predicted=np.array(predicted,np.float32)
                    maximum=max(maximum,float(np.max(abs(predicted.astype(float)-target))))
                    exact+=int(np.count_nonzero(predicted==target))
                candidates.append({'b0_step_bits':f'0x{0x3cff2c09+db:08x}',
                    'a1_step_bits':f'0x{0xbdfe3b7e+da:08x}', 'a2_bit_increment':f'0x{a2inc+di:x}',
                    'complete_guard_max_error':maximum,'complete_guard_samples_exact':exact})
    exact=[r for r in candidates if r['complete_guard_max_error']==0]
    assert len(exact)==1
    command,library=compile_model();render=model_api();training=[]
    for path in sorted((ROOT/'probe-input').glob('*.wav')):
        x=wavfile.read(path)[1];target=wavfile.read(ROOT/'probe-reference/F0'/path.name)[1]
        prediction=render(x);difference=prediction.astype(float)-target
        training.append({'file':path.name,'raw_complete_stereo_max_error':float(np.max(abs(difference))),
            'raw_complete_stereo_rmse':float(np.sqrt(np.mean(difference*difference))),
            'exact_samples':int(np.count_nonzero(prediction==target)), 'total_samples':int(target.size)})
    write(ROOT/'coefficient-derivation.json',{'observable_phase_equations':rows,
        'float_curve_search':searches,'a2_observed_bit_increment':f'0x{a2inc:x}',
        '75_candidate_complete_guard_search':candidates,'unique_exact_guard_candidate':exact[0],
        'complete_training_recordings':training,'compile_command':command,'model_library_sha256':sha(library),
        'scope':'Training-only analytic reconstruction. Common initial coefficients and direct-form-I numerator shape are hypotheses tested by the later independent complete-waveform validation. No physical frequency/Q fitting.'})
    print('Derived unique quantized HP2 curve; training worst',max(r['raw_complete_stereo_max_error'] for r in training),flush=True)


def lock():
    path=ROOT/'CASCADE-MODEL-LOCK.json'
    if path.exists():raise FileExistsError(path)
    write(path,{'model_source_sha256':sha(ROOT/'HP-cascade-model.cpp'),
        'model_library_sha256':sha(ROOT/'generated-local-cascade.dylib'),
        'construction_module_sha256':sha(Path(experiment.__file__)),'validation_script_sha256':sha(Path(__file__)),
        'derivation_sha256':sha(ROOT/'coefficient-derivation.json'),
        'scope':'Isolated44.1 kHz cascade with both HP stages waking on the same frame; no output-stage normalization.',
        'next_validation_seed':2026121535,
        'guard_policy':'Among amplitudes1.1e-5/1.2e-5/1.3e-5/1.4e-5, inverseHP1 to linear guard. Require maxinput≤32 and model output<.9*floor. Select two lowest predicted full guard peaks before reference audio.',
        'case_policy':'Four new activation onsets5/29/67/131; random and sparse inverseHP1 left probes. Require both complete reference channels below floor; retain all cases and failures. No refit.'})
    print('Locked cascade model before fresh data',flush=True)


def generate():
    pin=json.loads((ROOT/'CASCADE-MODEL-LOCK.json').read_text())
    assert pin['model_source_sha256']==sha(ROOT/'HP-cascade-model.cpp') and pin['model_library_sha256']==sha(ROOT/'generated-local-cascade.dylib')
    folder=ROOT/'fresh-input'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir();render=model_api();guards=[]
    for amplitude in (1.1e-5,1.2e-5,1.3e-5,1.4e-5):
        target=np.float32((np.arange(FRAMES)+1)*np.float32(amplitude));right,hp1=experiment.inverse(target)
        x=np.column_stack((np.zeros(FRAMES,np.float32),right));prediction=render(x)
        peak=float(np.max(abs(prediction)))
        guards.append({'amplitude':amplitude,'input_peak':float(np.max(abs(right))),
            'predicted_hp1_first':float(hp1[0]),'predicted_cascade_peak':peak,
            'passes':bool(np.max(abs(right))<=32 and peak<.9*THRESHOLD and hp1[0]>THRESHOLD)})
    selected=sorted([r for r in guards if r['passes']],key=lambda r:r['predicted_cascade_peak'])[:2]
    assert len(selected)==2
    rng=np.random.default_rng(pin['next_validation_seed']);records=[]
    for index,onset in enumerate((5,29,67,131)):
        amplitude=selected[index%2]['amplitude'];right,_=experiment.inverse(np.float32((np.arange(FRAMES)+1)*np.float32(amplitude)))
        for kind in ('random','sparse'):
            target=np.zeros(FRAMES,np.float32)
            if kind=='random':target[:]=rng.integers(-8,9,FRAMES)*2.0**-29;target[0]=2.0**-28
            else:target[np.array([0,1,17,31,34,61])]=np.array([1,-2,4,-8,4,16])*2.0**-25
            left,_=experiment.inverse(target)
            x=np.zeros((onset+FRAMES,2),np.float32);x[onset:]=np.column_stack((left,right))
            prediction=render(x)
            assert np.max(abs(x))<=32 and np.max(abs(prediction))<THRESHOLD
            name=f'{kind}_{onset:03}.wav';wavfile.write(folder/name,RATE,x)
            np.save(ROOT/(name[:-4]+'-fresh-predicted.npy'),prediction)
            records.append({'file':name,'activation':onset,'guard_amplitude':amplitude,
                'input_sha256':sha(folder/name),'predicted_audio_sha256':sha(ROOT/(name[:-4]+'-fresh-predicted.npy')),
                'predicted_complete_peak':float(np.max(abs(prediction)))})
    write(ROOT/'fresh-input-lock.json',{'model_lock_sha256':sha(ROOT/'CASCADE-MODEL-LOCK.json'),
        'seed':pin['next_validation_seed'],'all_guard_candidates':guards,'selected_guards':selected,'cases':records})
    print('Generated8lockedfreshcascadeprobes',flush=True)


def validate():
    pin=json.loads((ROOT/'CASCADE-MODEL-LOCK.json').read_text());inputs=json.loads((ROOT/'fresh-input-lock.json').read_text())
    assert pin['model_source_sha256']==sha(ROOT/'HP-cascade-model.cpp') and pin['model_library_sha256']==sha(ROOT/'generated-local-cascade.dylib')
    assert inputs['model_lock_sha256']==sha(ROOT/'CASCADE-MODEL-LOCK.json')
    rows=[]
    for case in inputs['cases']:
        p=ROOT/'fresh-reference/F0'/case['file'];target=wavfile.read(p)[1]
        prediction=np.load(ROOT/(case['file'][:-4]+'-fresh-predicted.npy'))
        assert sha(ROOT/'fresh-input'/case['file'])==case['input_sha256']
        assert sha(ROOT/(case['file'][:-4]+'-fresh-predicted.npy'))==case['predicted_audio_sha256']
        difference=prediction.astype(float)-target
        rows.append({**case,'reference_sha256':sha(p),'raw_complete_stereo_max_error':float(np.max(abs(difference))),
            'raw_complete_stereo_rmse':float(np.sqrt(np.mean(difference*difference))),
            'exact_complete_stereo_samples':int(np.count_nonzero(prediction==target)),'complete_stereo_samples':int(target.size),
            'exact_active_stereo_samples':int(np.count_nonzero(prediction[-FRAMES:]==target[-FRAMES:])),
            'reference_complete_peak':float(np.max(abs(target))),
            'downstream_asleep_requirement':bool(np.max(abs(target))<THRESHOLD)})
    write(ROOT/'fresh-results.json',{'model_lock_sha256':sha(ROOT/'CASCADE-MODEL-LOCK.json'),'rows':rows,
        'worst_raw_complete_stereo_error':max(r['raw_complete_stereo_max_error'] for r in rows),
        'active_stereo_samples_exact':sum(r['exact_active_stereo_samples'] for r in rows),
        'active_stereo_samples_total':len(rows)*FRAMES*2,
        'all_isolation_requirements_pass':all(r['downstream_asleep_requirement'] for r in rows),
        'scope':'Fresh isolated two-HP cascade only; full plugin nonlinear stages remain unvalidated by this study.'})
    print('Fresh cascade exactactive',sum(r['exact_active_stereo_samples'] for r in rows),'/',len(rows)*FRAMES*2,
        'rawmax',max(r['raw_complete_stereo_max_error'] for r in rows),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('derive','lock','generate','validate'));a=p.parse_args()
    {'derive':derive,'lock':lock,'generate':generate,'validate':validate}[a.command]()


if __name__=='__main__':main()
