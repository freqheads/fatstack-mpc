#!/usr/bin/env python3
"""Causal single-HP identification using a just-above-idle stereo guard."""
import argparse
import ctypes
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from scipy.io import wavfile

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/hp-identification/hp1-isolation'
HOST=PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(48000,96000)
THRESHOLD=float.fromhex('0x1.4f8bp-17')
FLOOR_ABOVE=float(np.nextafter(np.float32(THRESHOLD),np.float32(np.inf)))
FRAMES=4096


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def bits(value):return int(np.array(np.float32(value)).view(np.uint32))
def frombits(value):return float(np.array(value,np.uint32).view(np.float32))


def generate():
    ROOT.mkdir(parents=True,exist_ok=False)
    dump(ROOT/'DECLARATION.json',{
      'scope':'Separately authorized causal isolation, not expansion of the failed rational inference.',
      'hypothesis':'A right input just above the public idle floor keeps HP1 awake while its attenuated output remains below the floor. Subthreshold left impulses then expose only HP1, provided first feedthrough, right-only/full output, recurrence and guard controls corroborate isolation.',
      'threshold':THRESHOLD,'first_guard_value':FLOOR_ABOVE,
      'guard_controls':{'constant':'nextafter(threshold,+inf)',
                        'slow':'same+n*2^-30',
                        'requested':'same+n*2^-22; explicit falsifier, expected possible downstream wake without44.1startup ramp'},
      'training':{'rates':list(RATES),'frames':FRAMES,'host_block':1,'warmup':0,
                  'left':'signed2^-17 pulses at0,7,31,65,257,1001 under constant guard; signed2^-18 at7,257; three right-only guard controls'},
      'gates':'Require observed complete right/left output below threshold for accepted guard; compare initial right feedthrough with plausible single-HP b0 near1, verify second-order recurrence, compare right output unchanged by left probes and exact amplitude/sign/onset invariance.',
      'inference':'Direct power-of-two first feedthrough gives b0float bits if stable across onsets/signs/levels. Estimate a1/a2 from post-impulse second differences in a well-conditioned real regression.',
      'bounded_realization':'Only if validated guard and stable direct b0: denominator float centers from isolated recurrence plus/minus4ULP (81combos); b1=-2*b0,b2=b0 hypothesis tested by all samples; eight independently authored float/double forms from v5 arithmetic kernel; gain1, one stage. Screen all complete raw samples of one pulse; score best16 on every constant guard training probe. No neighborhood expansion.',
      'promotion':'Require exact complete left+right waveform equality on all declared valid training probes before freezing a candidate for fresh seed/onsets/levels. Preserve every mismatch. No product edits.',
      'public_access':'Public plugin parameter/audio API only, no proprietary code/binary analysis.'})
    for rate in RATES:
        folder=ROOT/f'input-{rate}';folder.mkdir();records=[]
        probes={}
        for name,slope in [('constant',0),('slow',2**-30),('requested',2**-22)]:
            audio=np.zeros((FRAMES,2),np.float32)
            audio[:,1]=(FLOOR_ABOVE+np.arange(FRAMES)*slope).astype(np.float32)
            probes['guard_'+name]=audio
        for onset,amplitude in [(n,2**-17) for n in (0,7,31,65,257,1001)]+[(n,2**-18) for n in (7,257)]:
            for sign in (1,-1):
                name=f'pulse_{onset}_p{int(-np.log2(amplitude))}_'+('pos' if sign==1 else 'neg')
                audio=probes['guard_constant'].copy();audio[onset,0]=sign*amplitude;probes[name]=audio
        for name,audio in probes.items():
            path=folder/(name+'.wav');wavfile.write(path,rate,audio);records.append({'file':path.name,'sha256':sha(path)})
        dump(folder/'INPUTS.json',{'sample_rate':rate,'frames':FRAMES,'files':records})
    dump(ROOT/'plan.json',{'cases':[{'name':'F0_C0','parameters':{'0':0,'1':0,'2':.5}}]})
    print('Declared HP1 causal guard/isolation experiment; generated19probes/rate.',flush=True)


def render():
    for rate in RATES:
        output=ROOT/f'reference-{rate}';assert not output.exists()
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(ROOT/f'input-{rate}'),'--output',str(output),
                 '--plan',str(ROOT/'plan.json'),'--sample-rate',str(rate),'--block-size','1']
        with (ROOT/f'reference-{rate}.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        dump(ROOT/f'provenance-{rate}.json',{'command':command,'exit_code':result.returncode,
             'outputs_sha256':{str(path.relative_to(ROOT)):sha(path) for path in output.rglob('*') if path.is_file()}})
        result.check_returncode();print('Rendered causal HP1',rate,flush=True)


def analyze():
    destination=ROOT/'analysis';destination.mkdir(exist_ok=False);reports=[]
    for rate in RATES:
        folder=ROOT/f'reference-{rate}/F0_C0';guard=wavfile.read(folder/'guard_constant.wav')[1]
        controls=[]
        for name in ('constant','slow','requested'):
            audio=wavfile.read(folder/f'guard_{name}.wav')[1]
            controls.append({'guard':name,'right_peak':float(np.max(abs(audio[:,1]))),
                             'right_first_ratio':float(audio[0,1]/FLOOR_ABOVE),
                             'right_samples_over_threshold':int(np.count_nonzero(abs(audio[:,1])>THRESHOLD)),
                             'first16_right':audio[:16,1].astype(float).tolist()})
        pulse_rows=[];all_b0=[];aligned=[]
        for path in sorted(folder.glob('pulse_*.wav')):
            parts=path.stem.split('_');onset=int(parts[1]);amplitude=(2**-int(parts[2][1:]))*(1 if parts[3]=='pos' else -1)
            audio=wavfile.read(path)[1];response=audio[onset:,0].astype(float)
            coefficient=float(response[0]/amplitude);all_b0.append(bits(coefficient))
            aligned.append(response/amplitude)
            pulse_rows.append({'probe':path.name,'onset':onset,'amplitude':amplitude,
                               'b0':coefficient,'b0_float_bits':bits(coefficient),
                               'left_peak':float(np.max(abs(audio[:,0]))),
                               'right_guard_max_difference':float(np.max(abs(audio[:,1].astype(float)-guard[:,1].astype(float)))),
                               'left_before_onset_max':float(np.max(abs(audio[:onset,0]))) if onset else 0})
        response=wavfile.read(folder/'pulse_7_p17_pos.wav')[1][7:,0].astype(float)
        y=response;delta2=y[3:]-2*y[2:-1]+y[1:-2]
        matrix=np.column_stack((y[2:-1]-y[1:-2],y[1:-2]))
        scale=np.maximum(np.maximum(abs(y[2:-1]),abs(y[1:-2])),1e-30)
        matrix/=scale[:,None];target=delta2/scale
        columns=np.sqrt(np.sum(matrix*matrix,axis=0));solution,_,_,singular=np.linalg.lstsq(matrix/columns,target,rcond=None);solution/=columns
        a1=-2-solution[0];a2=1+solution[0]-solution[1]
        error=y[3:]+a1*y[2:-1]+a2*y[1:-2]
        length=min(map(len,aligned));stack=np.stack([value[:length] for value in aligned]);invariance=float(np.max(abs(stack-stack[0])))
        valid=controls[0]['right_samples_over_threshold']==0 and all(row['left_peak']<THRESHOLD and row['right_guard_max_difference']==0 and row['left_before_onset_max']==0 for row in pulse_rows)
        report={'sample_rate':rate,'guard_controls':controls,'pulses':pulse_rows,'constant_guard_validated_by_observations':bool(valid),
                'b0_unique_float_bits':sorted(set(all_b0)),'normalized_response_onset_sign_level_max_difference':invariance,
                'isolated_ar_estimate':{'a1':float(a1),'a2':float(a2),'a1_float':float(np.float32(a1)),
                     'a2_float':float(np.float32(a2)),'a1_float_bits':bits(a1),'a2_float_bits':bits(a2),
                     'raw_recurrence_rmse':float(np.sqrt(np.mean(error*error))),'raw_recurrence_max':float(np.max(abs(error))),
                     'scaled_matrix_condition':float(singular[0]/singular[-1])},
                'eligible_for_bounded_realization':bool(valid and len(set(all_b0))==1 and invariance==0)}
        dump(destination/f'results-{rate}.json',report);reports.append(report)
        print(rate,'valid',valid,'b0bits',[hex(n) for n in sorted(set(all_b0))],'invariance',invariance,'AR',report['isolated_ar_estimate'],flush=True)
        print(' guards',controls,flush=True)
    dump(destination/'SUMMARY.json',{'both_rates_eligible':all(row['eligible_for_bounded_realization'] for row in reports),
         'rates':reports})


def realize():
    destination=ROOT/'causal-realization';destination.mkdir(exist_ok=False)
    dump(destination/'DECLARATION.json',{
      'authorization':'Root followup: do not require literal zero for isolation; bound matched zero/+pulse/-pulse bias separately, retain complete raw errors.',
      'new_discriminator':'First two impulse samples expose a1 by the exact candidate FMA equation. This is a different causal inference from the rejected biased tail-AR centers, not a widened neighborhood.',
      'coefficient_space':'b0direct power-of-two feedthrough; b1=-2*b0,b2=b0. a1 unique nearest float to -2-h1/h0 from onset0, required corroboration across onsets/signs. a2 nearest float from h2 equation with that a1, plus/minus4ULP. Nine denominators, eight declared arithmetic forms:72configs/rate.',
      'right_noise_control':'Require right waveform unchanged by every left pulse and all observed accepted-guard outputs below idle threshold; retain pre-onset noise and matched right-only left output, do not trim/mask raw scoring.',
      'evaluation':'Screen full stereo pulse7p17positive output; then union top16RMS and top16maximum configurations over every constant-guard pulse plus constant/slow right-only guards. Requested fast ramp excluded because independently observed to wake downstream.',
      'acceptance':'No complete-render exactness claim unless all raw samples match. Signal-supported equality and matched zero/antipolar diagnostics are reported separately for identification only. No product change.'})
    source=PROJECT/'measurements/refinement-v5-2026-12-15/hp/arithmetic.cpp'
    shutil.copy2(source,destination/'arithmetic.cpp');library=destination/'libarithmetic.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(destination/'arithmetic.cpp'),'-o',str(library)]
    subprocess.run(command,check=True)
    api=ctypes.CDLL(str(library)).render;fp=ctypes.POINTER(ctypes.c_float);dp=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,fp,fp,dp,ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_int];api.restype=None
    def simulate(audio,coefficients,mode):
        audio=np.ascontiguousarray(audio,np.float32);coefficients=np.ascontiguousarray(coefficients,np.float64)
        output=np.empty_like(audio)
        api(len(audio),audio.ctypes.data_as(fp),output.ctypes.data_as(fp),coefficients.ctypes.data_as(dp),1,1.,1,1,mode)
        return output
    def metric(actual,expected):
        delta=actual.astype(float)-expected.astype(float)
        return {'rmse':float(np.sqrt(np.mean(delta*delta))),'max_abs':float(np.max(abs(delta))),
                'samples':int(delta.size),'exact_samples':int(np.count_nonzero(delta==0))}
    reports=[]
    for rate in RATES:
        analysis=json.loads((ROOT/f'analysis/results-{rate}.json').read_text())
        assert len(analysis['b0_unique_float_bits'])==1
        assert all(row['right_guard_max_difference']==0 and row['left_peak']<THRESHOLD for row in analysis['pulses'])
        assert all(row['right_samples_over_threshold']==0 for row in analysis['guard_controls'] if row['guard'] in ('constant','slow'))
        inputs={};references={}
        for path in (ROOT/f'input-{rate}').glob('*.wav'):
            if path.stem=='guard_requested':continue
            inputs[path.stem]=wavfile.read(path)[1]
            references[path.stem]=wavfile.read(ROOT/f'reference-{rate}/F0_C0'/path.name)[1]
        h=references['pulse_0_p17_pos'][:3,0].astype(float)/(2**-17)
        b0=frombits(analysis['b0_unique_float_bits'][0]);a1=float(np.float32(-2-h[1]/h[0]));a1_bits=bits(a1)
        a2_center=bits((b0-a1*h[1]-h[2])/b0)
        candidates=[]
        for a2_bits,mode in itertools.product(range(a2_center-4,a2_center+5),range(8)):
            a2=frombits(a2_bits);coefficients=[b0,-2*b0,b0,a1,a2]
            if not (abs(a2)<1 and 1+a1+a2>0 and 1-a1+a2>0):continue
            score=metric(simulate(inputs['pulse_7_p17_pos'],coefficients,mode),references['pulse_7_p17_pos'])
            candidates.append({'id':len(candidates),'coefficients':coefficients,'a1_bits':a1_bits,'a2_bits':a2_bits,'mode':mode,'screen':score})
        selected={row['id'] for row in sorted(candidates,key=lambda x:(x['screen']['rmse'],x['id']))[:16]}
        selected.update(row['id'] for row in sorted(candidates,key=lambda x:(x['screen']['max_abs'],x['id']))[:16])
        evaluated=[]
        for candidate in candidates:
            if candidate['id'] not in selected:continue
            rows=[];sum_squared=0;samples=0;maximum=0;exact=0
            for name,audio in sorted(inputs.items()):
                prediction=simulate(audio,candidate['coefficients'],candidate['mode']);expected=references[name]
                score=metric(prediction,expected);rows.append({'probe':name,**score})
                sum_squared+=score['rmse']**2*score['samples'];samples+=score['samples'];maximum=max(maximum,score['max_abs']);exact+=score['exact_samples']
            evaluated.append({**candidate,'per_probe':rows,'total':{'rmse':float(np.sqrt(sum_squared/samples)),
                               'max_abs':maximum,'samples':samples,'exact_samples':exact}})
        evaluated.sort(key=lambda x:(x['total']['rmse'],x['id']))
        report={'sample_rate':rate,'b0_bits':bits(b0),'a1_bits':a1_bits,'a2_center_bits':a2_center,
                'configuration_count':len(candidates),'screen':candidates,'evaluated':evaluated,
                'best':evaluated[0],'all_raw_exact':any(row['total']['exact_samples']==row['total']['samples'] for row in evaluated)}
        reports.append(report);dump(destination/f'results-{rate}.json',report)
        print(rate,'BEST',json.dumps(evaluated[0]),flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'both_rates_raw_exact':all(row['all_raw_exact'] for row in reports),
                                    'kernel_sha256':sha(destination/'arithmetic.cpp'),'compile_command':command})


def fresh():
    destination=ROOT/'fresh';destination.mkdir(exist_ok=False)
    kernel=ROOT/'causal-realization/arithmetic.cpp';library=ROOT/'causal-realization/libarithmetic.dylib'
    models={str(rate):json.loads((ROOT/f'causal-realization/results-{rate}.json').read_text())['best'] for rate in RATES}
    freeze={'models':{rate:{key:value[key] for key in ('coefficients','a1_bits','a2_bits','mode')} for rate,value in models.items()},
            'kernel_sha256':sha(kernel),'library_sha256':sha(library),'fresh_seed':2026121539,'frames':8192,
            'scope':'Freeze supported HP1 signal arithmetic; zero-history bias remains unresolved and its full raw errors are retained. Fresh nonzero left signals check whether arithmetic predicts complete waveforms without that silent-history confound.',
            'fresh_probes':['nonzero uniform random','nonzero DC plus sparse binary impulses','alternating binary plus sparse impulses','positive offset plus chirp'],
            'guards':['constant','slow2^-30'],'metric':'Every raw stereo sample, no trim/mask/alignment/gain fitting. No refit or product change.'}
    dump(destination/'COEFFICIENT-FREEZE.json',freeze)
    api=ctypes.CDLL(str(library)).render;fp=ctypes.POINTER(ctypes.c_float);dp=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,fp,fp,dp,ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_int];api.restype=None
    reports=[]
    for rate in RATES:
        input_directory=destination/f'input-{rate}';input_directory.mkdir();rng=np.random.default_rng(2026121539+rate);frames=8192
        signals={};signals['random_nonzero']=rng.uniform(-2**-20,2**-20,frames).astype(np.float32)
        signals['sparse_offset']=np.full(frames,2**-22,np.float32)
        signals['alternating_sparse']=(np.where(np.arange(frames)%2,-1,1)*2**-20).astype(np.float32)
        for name in ('sparse_offset','alternating_sparse'):
            positions=rng.choice(np.arange(64,frames-64),13,replace=False)
            signals[name][positions]+=rng.choice([-1,1],13)*rng.choice([2**-19,2**-18],13)
        t=np.arange(frames)/rate;frequency=73*t+(18000-73)*t*t/(2*(frames/rate))
        signals['offset_chirp']=(2**-21+2**-22*np.sin(2*np.pi*frequency)).astype(np.float32)
        records=[]
        for index,(name,left) in enumerate(signals.items()):
            left[left==0]=np.float32(2**-30)
            audio=np.empty((frames,2),np.float32);audio[:,0]=left
            audio[:,1]=(FLOOR_ABOVE+np.arange(frames)*(0 if index%2==0 else 2**-30)).astype(np.float32)
            path=input_directory/(name+'.wav');wavfile.write(path,rate,audio)
            records.append({'file':path.name,'sha256':sha(path),'zero_input_samples':int(np.count_nonzero(audio==0))})
        dump(input_directory/'INPUTS.json',{'sample_rate':rate,'seed':2026121539+rate,'files':records})
        output=destination/f'reference-{rate}'
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(input_directory),'--output',str(output),
                 '--plan',str(ROOT/'plan.json'),'--sample-rate',str(rate),'--block-size','1']
        with (destination/f'reference-{rate}.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        dump(destination/f'provenance-{rate}.json',{'command':command,'exit_code':result.returncode,
             'outputs_sha256':{str(path.relative_to(destination)):sha(path) for path in output.rglob('*') if path.is_file()}})
        result.check_returncode();rows=[];model=models[str(rate)]
        coefficients=np.ascontiguousarray(model['coefficients'],np.float64)
        for record in records:
            audio=np.ascontiguousarray(wavfile.read(input_directory/record['file'])[1],np.float32)
            expected=wavfile.read(output/'F0_C0'/record['file'])[1];prediction=np.empty_like(audio)
            api(len(audio),audio.ctypes.data_as(fp),prediction.ctypes.data_as(fp),coefficients.ctypes.data_as(dp),1,1.,1,1,model['mode'])
            error=prediction.astype(float)-expected.astype(float)
            rows.append({'probe':record['file'],'rmse':float(np.sqrt(np.mean(error*error))),
                         'max_abs':float(np.max(abs(error))),'exact_samples':int(np.count_nonzero(error==0)),
                         'samples':int(error.size),'reference_peak':float(np.max(abs(expected))),
                         'reference_samples_above_idle_floor':int(np.count_nonzero(abs(expected)>THRESHOLD))})
        report={'sample_rate':rate,'rows':rows,'all_raw_exact':all(row['exact_samples']==row['samples'] for row in rows),
                'source_kernel_unchanged':sha(kernel)==freeze['kernel_sha256'] and sha(library)==freeze['library_sha256']}
        reports.append(report);dump(destination/f'results-{rate}.json',report);print(rate,json.dumps(report),flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'all_raw_exact':all(row['all_raw_exact'] for row in reports),
                                    'no_refit':True,'freeze_sha256':sha(destination/'COEFFICIENT-FREEZE.json')})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('generate','render','analyze','realize','fresh'))
    args=parser.parse_args();globals()[args.command]()


if __name__=='__main__':main()
