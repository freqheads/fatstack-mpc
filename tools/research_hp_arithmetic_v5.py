#!/usr/bin/env python3
"""Bounded black-box identification of HP/C0 coefficient and state arithmetic."""

from dsp_lab.provenance import sha256 as digest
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

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT/'measurements/refinement-v5-2026-12-15/hp'
HOST = PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
BASELINE = PROJECT/'dist/0.2.4/FATSTACK.vst3'
SOURCE_HASH = '8de1be7ed587027b1a3bdaaaf58b375cc8b8641b9a28ba2f8c24ce0529b8c056'
RATES = (48000,96000)
FRAMES = 65536
SEED = 202612151701
GAIN = 1.1219635009765625


def plugin_binary(plugin):
    files=[path for path in (plugin/'Contents/MacOS').iterdir() if path.is_file()]
    if len(files)!=1:raise ValueError('Expected exactly one plugin executable')
    return files[0]


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def generate():
    ROOT.mkdir(parents=True,exist_ok=False)
    source=PROJECT/'plugins/Fatstack/src/Fatstack.cpp'
    assert digest(source)==SOURCE_HASH
    shutil.copy2(source,ROOT/'baseline-0.2.4.cpp')
    shutil.copy2(PROJECT/'plugins/Fatstack/src/FastApproxMath.h',ROOT/'FastApproxMath.h')
    write_json(ROOT/'MODEL-SPACE.json',{
        'baseline_source_sha256':SOURCE_HASH,'baseline_binary_sha256':digest(BASELINE/'Contents/MacOS/FATSTACK'),
        'seed':SEED,'rates':list(RATES),'frames_per_cycle':FRAMES,'warmup_cycles':1,
        'prior_rejections':'V4 full physical retunes regressed settled RMS; initial-only and 32-frame hybrid failed broad acceptance. Beta0.25 was accepted as an approximation, not exact coefficient identification.',
        'coefficient_space':{'hp_frequencies_hz':[20,30],'common_q':[2/3,2**-.5],
                             'methods':['double design rounded to float','float reciprocal','float division','double trig then float reciprocal'],
                             'color0':['none','float reciprocal BW1.893','float division BW1.893','float reciprocal BW1.9','float division BW1.9']},
        'ranking':'Complex periodic transfer picks top8 coefficient sets per rate; no continuous parameter fitting.',
        'explicit_arithmetic':'Both HP orders; C0 stage omitted or inserted at each of3 positions; fixed makeup before/between/after stages;8 declared state/evaluation orders.',
        'stability':'Strict Jury inequalities before simulation; no unstable candidate accepted.',
        'acceptance':'Require lower raw RMS and raw maximum than the frozen baseline at both rates on declared training probes before freezing a winner for new validation.',
        'proprietary_access':'Public audio parameter/render API only; no proprietary source/disassembly inspection.'})
    for rate in RATES:
        folder=ROOT/f'input-{rate}';folder.mkdir();rng=np.random.default_rng(SEED+rate)
        white=rng.normal(size=(FRAMES,2));white/=np.max(abs(white));unit=white.astype(np.float32)
        low=(unit*np.float32(2**-11)).astype(np.float32)
        probes={'noise_pow2_low':low,'noise_pow2_mid':low*np.float32(32),'noise_pow2_high':low*np.float32(256),
                'noise_ratio_0037':unit*np.float32(.0037),'noise_ratio_027':unit*np.float32(.027)}
        alternating=np.where(np.arange(FRAMES)%2,-1.,1.);levels=np.array([.03125,.125,.0037,.027,-.0625])
        level=levels[np.minimum(np.arange(FRAMES)*5//FRAMES,4)]
        probes['nyquist_steps']=np.column_stack((alternating*level,-alternating*level*.7)).astype(np.float32)
        impulse=np.zeros((FRAMES,2),np.float32)
        for i,position in enumerate((73,1301,5211,FRAMES//3,2*FRAMES//3,FRAMES-7000)):
            impulse[position]=((-1)**i*(.0037,.027,.125)[i%3],(-1)**(i+1)*(.00259,.0189,.0875)[i%3])
        probes['impulse_train']=impulse
        records=[]
        for name,audio in probes.items():
            path=folder/(name+'.wav');wavfile.write(path,rate,audio);records.append({'file':path.name,'sha256':digest(path)})
        write_json(folder/'INPUTS.json',{'sample_rate':rate,'frames':FRAMES,'seed':SEED+rate,'files':records})
    write_json(ROOT/'reference-plan.json',{'cases':[{'name':'F0_C0','parameters':{'0':0,'1':0,'2':.5}}]})
    write_json(ROOT/'baseline-plan.json',{'cases':[{'name':'F0_C0','parameters':{'Output':.8,'Fatness':0,'Color':0,'Gain':.5}}]})
    print('Frozen baseline and declared v5 grid; generated training probes.')


def render(label):
    plugin=REFERENCE if label=='reference' else BASELINE
    if label=='baseline':
        assert digest(plugin/'Contents/MacOS/FATSTACK')==json.loads((ROOT/'MODEL-SPACE.json').read_text())['baseline_binary_sha256']
    for rate in RATES:
        destination=ROOT/f'{label}-{rate}'
        existing=destination.exists()
        command=[str(HOST),'--plugin',str(plugin),'--input',str(ROOT/f'input-{rate}'),'--output',str(destination),
                 '--plan',str(ROOT/f'{label}-plan.json'),'--sample-rate',str(rate),'--block-size','128','--warmup-cycles','1']
        if existing:
            manifest=json.loads((destination/'F0_C0/manifest.json').read_text())
            assert manifest['sample_rate']==rate and manifest['warmup_cycles']==1
            assert {p.name for p in (destination/'F0_C0').glob('*.wav')}=={p.name for p in (ROOT/f'input-{rate}').glob('*.wav')}
        else:
            with (ROOT/f'{label}-{rate}.log').open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
        write_json(ROOT/f'provenance-{label}-{rate}.json',{'command':command,'plugin_binary_sha256':digest(plugin_binary(plugin)),
                   'completed_render_existed_before_provenance_capture':existing,
                   'outputs':{str(p.relative_to(ROOT)):digest(p) for p in destination.rglob('*.wav')}})
        print('Rendered',label,rate,flush=True)


def superposition():
    rows=[]
    for rate in RATES:
        directory=ROOT/f'reference-{rate}/F0_C0';low=wavfile.read(directory/'noise_pow2_low.wav')[1].astype(float)
        for name,scale in (('noise_pow2_mid.wav',32),('noise_pow2_high.wav',256)):
            value=wavfile.read(directory/name)[1].astype(float);error=value-low*scale
            rows.append({'sample_rate':rate,'probe':name,'scale':scale,'max_abs_error':float(np.max(abs(error))),
                         'rmse':float(np.sqrt(np.mean(error*error))),'exact':bool(np.array_equal(value,low*scale)),
                         'peak':float(np.max(abs(value)))})
        # An arbitrary ratio distinguishes rounding from exact binary scaling.
        a=wavfile.read(ROOT/f'input-{rate}/noise_ratio_0037.wav')[1].astype(float)
        b=wavfile.read(ROOT/f'input-{rate}/noise_ratio_027.wav')[1].astype(float)
        ratio=.027/.0037
        input_error=float(np.max(abs(b-a*ratio)))
        y=wavfile.read(directory/'noise_ratio_0037.wav')[1].astype(float)
        z=wavfile.read(directory/'noise_ratio_027.wav')[1].astype(float);error=z-y*ratio
        rows.append({'sample_rate':rate,'probe':'arbitrary_ratio_027_over_0037','scale':ratio,
                     'input_rounding_max':input_error,'max_abs_error':float(np.max(abs(error))),
                     'rmse':float(np.sqrt(np.mean(error*error))),'peak':float(np.max(abs(z)))})
    write_json(ROOT/'amplitude-superposition.json',rows);print(json.dumps(rows,indent=2))


def hp_coefficients(rate,frequency,q,method):
    f=np.float32
    if method==0:
        w=2*np.pi*frequency/rate;c=np.cos(w);a=np.sin(w)/(2*q)
        return (np.array([(1+c)/2,-1-c,(1+c)/2,-2*c,1-a])/(1+a)).astype(np.float32).astype(float)
    if method==3:w=2*np.pi*frequency/rate
    else:w=f(f(2*np.pi)*f(f(frequency)/f(rate)))
    c=f(np.cos(w));s=f(np.sin(w));a=f(s/f(f(2)*f(q)));a0=f(f(1)+a)
    numerator=np.array([f(f(f(1)+c)*f(.5)),f(-f(f(1)+c)),f(f(f(1)+c)*f(.5)),f(f(-2)*c),f(f(1)-a)],np.float32)
    if method==2:return np.asarray(numerator/a0,np.float32).astype(float)
    return np.asarray(numerator*f(f(1)/a0),np.float32).astype(float)


def eq_coefficients(rate,bandwidth,division):
    f=np.float32;w=f(f(2*np.pi)*f(f(40)/f(rate)));s=f(np.sin(w));c=f(np.cos(w))
    exponent=f(f(f(f(np.log(2)/2)*f(bandwidth))*w)/s);a=f(s*f(np.sinh(exponent)));a0=f(f(1)+a)
    values=np.array([a0,f(f(-2)*c),f(f(1)-a),f(f(-2)*c),f(f(1)-a)],np.float32)
    return (np.asarray(values/a0,np.float32) if division else np.asarray(values*f(f(1)/a0),np.float32)).astype(float)


def coefficient_sets(rate):
    output=[]
    for q,method in itertools.product((2/3,2**-.5),range(4)):
        hps=np.stack([hp_coefficients(rate,frequency,q,method) for frequency in (20,30)])
        for name,eq in [('none',None),*[(f'bw{bw}_'+('divide' if divide else 'reciprocal'),eq_coefficients(rate,bw,divide))
                                     for bw,divide in itertools.product((1.893,1.9),(False,True))]]:
            stages=hps if eq is None else np.vstack((hps,eq))
            stable=bool(np.all(abs(stages[:,4])<1) and np.all(1+stages[:,3]+stages[:,4]>0) and np.all(1-stages[:,3]+stages[:,4]>0))
            output.append({'id':len(output),'q':q,'hp_method':method,'eq':name,'hp_coefficients':hps.tolist(),
                           'eq_coefficients':None if eq is None else eq.tolist(),'stable':stable})
    return output


def complex_response(stages,frequencies,rate,gain=GAIN):
    z=np.exp(-2j*np.pi*frequencies/rate);result=np.ones(len(z),complex)*gain
    for b0,b1,b2,a1,a2 in stages:result*=(b0+b1*z+b2*z*z)/(1+a1*z+a2*z*z)
    return result


def rank():
    reports=[]
    for rate in RATES:
        x=wavfile.read(ROOT/f'input-{rate}/noise_pow2_high.wav')[1].astype(float)
        y=wavfile.read(ROOT/f'reference-{rate}/F0_C0/noise_pow2_high.wav')[1].astype(float)
        xf=np.fft.rfft(x,axis=0);yf=np.fft.rfft(y,axis=0);freq=np.fft.rfftfreq(len(x),1/rate)
        wanted=np.unique(np.r_[np.arange(8,501,2),np.geomspace(510,20000,170)])
        ids=np.unique(np.rint(wanted*len(x)/rate).astype(int));power=np.sum(abs(xf[ids])**2,axis=1)
        measured=np.sum(xf[ids].conj()*yf[ids],axis=1)/power;weight=np.sqrt(power/np.mean(power))/np.maximum(abs(measured),.02)
        values=coefficient_sets(rate)
        for value in values:
            stages=value['hp_coefficients']+([] if value['eq_coefficients'] is None else [value['eq_coefficients']])
            predicted=complex_response(stages,freq[ids],rate)
            value['complex_weighted_mse']=float(np.mean(abs((predicted-measured)*weight)**2))
            value['complex_max']=float(np.max(abs(predicted-measured)))
        values.sort(key=lambda value:value['complex_weighted_mse'])
        reports.append({'sample_rate':rate,'candidates':values,'selected_ids':[x['id'] for x in values if x['stable']][:8]})
        print(rate,'best',json.dumps(values[:3],indent=2))
    write_json(ROOT/'coefficient-rank.json',reports)


def rank_public():
    public=ROOT/'public-fastapprox';public.mkdir(exist_ok=False)
    upstream=PROJECT.parent/'fastapprox/fastapprox/src'
    for name in ('fasttrig.h','sse.h'):shutil.copy2(upstream/name,public/name)
    shutil.copy2(PROJECT/'measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/COPYING',public/'COPYING')
    declaration={'reason':'Standard-trig nominal coefficient grid did not explain the measured transfer. The already identified public fastapprox library also supplies trig/tan functions not previously tested.',
                 'profile':['strict','contract','fast'],'formulas':['RBJ sin/cos','bilinear tan prewarp'],
                 'trig_pairs':'stdlib pair; matching fast/fastfull/faster/fasterfull pairs; each public sine with stdlib cosine; stdlib sine with each public cosine.',
                 'tan':'stdlib, fasttan, fasttanfull, fastertan, fastertanfull',
                 'normalization':['float reciprocal','float division'],'frequencies_hz':[20,30],'common_q':[2/3,2**-.5],
                 'continuous_fitting':False,'license':'Public fastapprox BSD-3-Clause; full source/header notices retained.',
                 'headers_sha256':{p.name:digest(p) for p in public.iterdir()}}
    write_json(ROOT/'GRID-PUBLIC-MATH.json',declaration)
    source=r'''
#include <math.h>
#include "fasttrig.h"
__attribute__((visibility("default"))) float trig(float x,int operation,int variant){
 if(operation==0){switch(variant){case0:return sinf(x);case1:return fastsin(x);case2:return fastsinfull(x);case3:return fastersin(x);default:return fastersinfull(x);}}
 if(operation==1){switch(variant){case0:return cosf(x);case1:return fastcos(x);case2:return fastcosfull(x);case3:return fastercos(x);default:return fastercosfull(x);}}
 switch(variant){case0:return tanf(x);case1:return fasttan(x);case2:return fasttanfull(x);case3:return fastertan(x);default:return fastertanfull(x);}
}
'''.replace('case0','case 0').replace('case1','case 1').replace('case2','case 2').replace('case3','case 3')
    (public/'bridge.c').write_text(source);apis={}
    for profile,flags in [('strict',['-ffp-contract=off']),('contract',['-ffp-contract=fast']),('fast',['-ffast-math'])]:
        library=public/f'libtrig-{profile}.dylib'
        subprocess.run(['clang','-std=c99','-O3',*flags,'-fvisibility=hidden','-shared','-dynamiclib',str(public/'bridge.c'),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).trig;api.argtypes=[ctypes.c_float,ctypes.c_int,ctypes.c_int];api.restype=ctypes.c_float;apis[profile]=api
    reports=[];f=np.float32
    for rate in RATES:
        values=coefficient_sets(rate)
        eqs=[('none',None),*[(f'bw{bw}_'+('divide' if divide else 'reciprocal'),eq_coefficients(rate,bw,divide))
                            for bw,divide in itertools.product((1.893,1.9),(False,True))]]
        specs=[('rbj',s,c) for s,c in [(0,0),*[(v,v) for v in range(1,5)],*[(v,0) for v in range(1,5)],*[(0,v) for v in range(1,5)]]]
        specs += [('tan',v,v) for v in range(5)]
        for (profile,api),(form,sv,cv),q,division in itertools.product(apis.items(),specs,(2/3,2**-.5),(False,True)):
            sections=[]
            for frequency in (20,30):
                if form=='rbj':
                    w=f(f(2*np.pi)*f(f(frequency)/f(rate)));s=f(api(w,0,sv));c=f(api(w,1,cv));a=f(s/f(f(2)*f(q)));a0=f(f(1)+a)
                    numerator=np.array([f(f(f(1)+c)*f(.5)),f(-f(f(1)+c)),f(f(f(1)+c)*f(.5)),f(f(-2)*c),f(f(1)-a)],np.float32)
                else:
                    w=f(f(np.pi)*f(f(frequency)/f(rate)));k=f(api(w,2,sv));kk=f(k*k);kq=f(k/f(q));a0=f(f(f(1)+kq)+kk)
                    numerator=np.array([f(1),f(-2),f(1),f(f(2)*f(kk-f(1))),f(f(f(1)-kq)+kk)],np.float32)
                sections.append((np.asarray(numerator/a0,np.float32) if division else np.asarray(numerator*f(f(1)/a0),np.float32)).astype(float))
            hps=np.stack(sections)
            for name,eq in eqs:
                stages=hps if eq is None else np.vstack((hps,eq));stable=bool(np.all(abs(stages[:,4])<1) and np.all(1+stages[:,3]+stages[:,4]>0) and np.all(1-stages[:,3]+stages[:,4]>0))
                values.append({'id':len(values),'profile':profile,'form':form,'sin_variant':sv,'cos_variant':cv,'q':q,
                               'normalization':'divide' if division else 'reciprocal','eq':name,'hp_coefficients':hps.tolist(),
                               'eq_coefficients':None if eq is None else eq.tolist(),'stable':stable})
        x=wavfile.read(ROOT/f'input-{rate}/noise_pow2_high.wav')[1].astype(float);y=wavfile.read(ROOT/f'reference-{rate}/F0_C0/noise_pow2_high.wav')[1].astype(float)
        xf=np.fft.rfft(x,axis=0);yf=np.fft.rfft(y,axis=0);freq=np.fft.rfftfreq(len(x),1/rate);wanted=np.unique(np.r_[np.arange(8,501,2),np.geomspace(510,20000,170)])
        ids=np.unique(np.rint(wanted*len(x)/rate).astype(int));power=np.sum(abs(xf[ids])**2,axis=1);measured=np.sum(xf[ids].conj()*yf[ids],axis=1)/power;weight=np.sqrt(power/np.mean(power))/np.maximum(abs(measured),.02)
        for value in values:
            stages=value['hp_coefficients']+([] if value['eq_coefficients'] is None else [value['eq_coefficients']]);predicted=complex_response(stages,freq[ids],rate)
            value['complex_weighted_mse']=float(np.mean(abs((predicted-measured)*weight)**2));value['complex_max']=float(np.max(abs(predicted-measured)))
        values.sort(key=lambda value:value['complex_weighted_mse']);selected=[];seen=set()
        for value in values:
            key=tuple(np.array(value['hp_coefficients']).ravel())+tuple([] if value['eq_coefficients'] is None else value['eq_coefficients'])
            if value['stable'] and key not in seen:selected.append(value['id']);seen.add(key)
            if len(selected)==8:break
        reports.append({'sample_rate':rate,'candidates':values,'selected_ids':selected})
        print(rate,'declared candidates',len(values),'best',json.dumps(values[0],indent=2))
    write_json(ROOT/'public-coefficient-rank.json',reports)


def errors(actual,expected):
    delta=actual.astype(float)-expected.astype(float)
    return {'rmse':float(np.sqrt(np.mean(delta*delta))),'max_abs':float(np.max(abs(delta))),
            'squared_error':float(np.sum(delta*delta)),'samples':int(delta.size),
            'exact_samples':int(np.count_nonzero(delta==0))}


def aggregate(rows):
    samples=sum(row['samples'] for row in rows)
    squared=sum(row['squared_error'] for row in rows)
    return {'rmse':float(np.sqrt(squared/samples)),'max_abs':max(row['max_abs'] for row in rows),
            'squared_error':squared,'samples':samples,'exact_samples':sum(row['exact_samples'] for row in rows)}


def state_grid():
    destination=ROOT/'state-grid';destination.mkdir(exist_ok=False)
    sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
    write_json(destination/'DECLARATION.json',{
        'coefficient_rank_sha256':digest(ROOT/'public-coefficient-rank.json'),
        'kernel_sha256':digest(ROOT/'arithmetic.cpp'),
        'training_probes':'Existing seven warmed v5 F0/C0 probes per rate; no reference rerenders.',
        'candidate_selection':'Eight distinct stable coefficient sets already chosen by periodic complex response; both HP orders; omit C0 or insert selected C0 at each of three positions; gain at all stage boundaries; eight declared arithmetic modes. Deduplicate identical coefficient/order/gain/mode configurations.',
        'first_stage':'Raw-waveform RMSE and maximum on noise_pow2_high at each rate; retain union of 16 smallest RMSE and 16 smallest maximum configurations, with deterministic config ID ties.',
        'second_stage':'Score retained configurations over all seven predeclared probes; compare to authoritative frozen baseline VST3 outputs. Report best aggregate RMSE, smallest aggregate maximum, aggregate Pareto acceptance and all-probe Pareto acceptance.',
        'acceptance':'A frozen per-rate model must improve both aggregate raw RMS and raw maximum at both rates before any fresh heldout validation. All-probe acceptance is reported as a stricter secondary criterion. No production edits or continuous fitting.',
        'gain':GAIN,'cycles':2,'compile_flags':['-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden','-isystem',sdk+'/usr/include/c++/v1']})
    library=destination/'libarithmetic.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden','-isystem',sdk+'/usr/include/c++/v1',str(ROOT/'arithmetic.cpp'),'-o',str(library)]
    subprocess.run(command,check=True)
    api=ctypes.CDLL(str(library)).render
    float_pointer=ctypes.POINTER(ctypes.c_float);double_pointer=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,float_pointer,float_pointer,double_pointer,ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_int]
    api.restype=None
    def simulate(audio,stages,gain_position,mode):
        audio=np.ascontiguousarray(audio,np.float32);coefficients=np.ascontiguousarray(stages,np.float64)
        output=np.empty_like(audio)
        api(len(audio),audio.ctypes.data_as(float_pointer),output.ctypes.data_as(float_pointer),
            coefficients.ctypes.data_as(double_pointer),len(coefficients),GAIN,gain_position,2,mode)
        return output
    reports=[]
    for ranked in json.loads((ROOT/'public-coefficient-rank.json').read_text()):
        rate=ranked['sample_rate'];inputs={};references={};baselines={}
        for path in sorted((ROOT/f'input-{rate}').glob('*.wav')):
            inputs[path.stem]=wavfile.read(path)[1]
            references[path.stem]=wavfile.read(ROOT/f'reference-{rate}/F0_C0'/path.name)[1]
            baseline=wavfile.read(ROOT/f'baseline-{rate}/F0_C0'/path.name)[1]
            baselines[path.stem]=errors(baseline,references[path.stem])
        baseline_total=aggregate(list(baselines.values()));configs=[];seen=set()
        chosen={value['id']:value for value in ranked['candidates'] if value['id'] in ranked['selected_ids']}
        for coefficient_id in ranked['selected_ids']:
            value=chosen[coefficient_id];hp=value['hp_coefficients'];eq=value['eq_coefficients']
            for reverse in (False,True):
                ordered=hp[::-1] if reverse else hp
                for eq_position in ([-1] if eq is None else [-1,0,1,2]):
                    stages=ordered.copy()
                    if eq_position>=0:stages.insert(eq_position,eq)
                    for gain_position,mode in itertools.product(range(len(stages)+1),range(8)):
                        key=tuple(np.array(stages).ravel())+(gain_position,mode)
                        if key in seen:continue
                        seen.add(key);config={'id':len(configs),'coefficient_id':coefficient_id,'hp_reverse':reverse,
                                             'eq_position':eq_position,'gain_position':gain_position,'mode':mode,'stages':stages}
                        predicted=simulate(inputs['noise_pow2_high'],stages,gain_position,mode)
                        config['screen']=errors(predicted,references['noise_pow2_high']);configs.append(config)
        selected=set(row['id'] for row in sorted(configs,key=lambda row:(row['screen']['rmse'],row['id']))[:16])
        selected.update(row['id'] for row in sorted(configs,key=lambda row:(row['screen']['max_abs'],row['id']))[:16])
        evaluated=[]
        for config in configs:
            if config['id'] not in selected:continue
            per_probe={}
            for name,audio in inputs.items():
                output=simulate(audio,config['stages'],config['gain_position'],config['mode'])
                per_probe[name]=errors(output,references[name])
            config['per_probe']=per_probe;config['total']=aggregate(list(per_probe.values()))
            config['aggregate_acceptance']=bool(config['total']['rmse']<baseline_total['rmse'] and config['total']['max_abs']<baseline_total['max_abs'])
            config['all_probe_acceptance']=all(row['rmse']<baselines[name]['rmse'] and row['max_abs']<baselines[name]['max_abs'] for name,row in per_probe.items())
            evaluated.append(config)
        evaluated.sort(key=lambda row:(row['total']['rmse'],row['id']))
        report={'sample_rate':rate,'configuration_count':len(configs),'full_evaluation_count':len(evaluated),
                'baseline':{'per_probe':baselines,'total':baseline_total},'screen':configs,'evaluated':evaluated,
                'best_rmse_id':evaluated[0]['id'],'smallest_max_id':min(evaluated,key=lambda row:(row['total']['max_abs'],row['id']))['id'],
                'accepted_ids':[row['id'] for row in evaluated if row['aggregate_acceptance']],
                'all_probe_accepted_ids':[row['id'] for row in evaluated if row['all_probe_acceptance']]}
        reports.append(report)
        write_json(destination/f'results-{rate}.json',report)
        print(rate,'configs',len(configs),'baseline',baseline_total,'best',evaluated[0]['total'],
              'accepted',report['accepted_ids'],flush=True)
    write_json(destination/'SUMMARY.json',{'compile_command':command,'library_sha256':digest(library),
                'both_rates_accepted':all(report['accepted_ids'] for report in reports),
                'rates':[{key:report[key] for key in ('sample_rate','configuration_count','full_evaluation_count','baseline','best_rmse_id','smallest_max_id','accepted_ids','all_probe_accepted_ids')} for report in reports]})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('generate','render-reference','render-baseline','superposition','rank','rank-public','state-grid'))
    args=parser.parse_args()
    if args.command=='generate':generate()
    elif args.command.startswith('render-'):render(args.command[7:])
    elif args.command=='rank':rank()
    elif args.command=='rank-public':rank_public()
    elif args.command=='state-grid':state_grid()
    else:superposition()


if __name__=='__main__':main()
