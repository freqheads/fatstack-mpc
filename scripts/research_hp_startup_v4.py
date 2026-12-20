#!/usr/bin/env python3
"""Black-box identification of causal C0 high-pass startup, without compression."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import re
import itertools

import numpy as np
from numba import njit
from scipy.io import wavfile
from scipy.optimize import least_squares

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT/'measurements/refinement-v4-2026-12-15/hp-startup'
HOST = PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
CANDIDATE = PROJECT/'dist/0.2.3/FATSTACK.vst3'
RATE = 44100
NATIVE_BRIDGE = r'''
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "model.cpp"
#include <vector>
extern "C" __attribute__((visibility("default"))) void render(int count,const float* input,float* output,float fatness,float color,float gain,int block,double rate){
 Fatstack dsp;dsp.set(0,0);dsp.set(1,fatness);dsp.set(2,color);dsp.set(3,gain);dsp.prepare(rate,block);
 std::vector<float> left(count),right(count),outLeft(count),outRight(count);
 for(int i=0;i<count;++i){left[i]=input[i*2];right[i]=input[i*2+1];}
 for(int offset=0;offset<count;offset+=block){const float* in[]={left.data()+offset,right.data()+offset};float* out[]={outLeft.data()+offset,outRight.data()+offset};
  mpc::ProcessContext context;context.inputs=in;context.outputs=out;context.numInputs=context.numOutputs=2;context.numFrames=std::min(block,count-offset);dsp.process(context);}
 for(int i=0;i<count;++i){output[i*2]=outLeft[i];output[i*2+1]=outRight[i];}
}
'''


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def compile_helpers(sources,temporary):
    libraries={}
    for label,path in sources.items():
        build=Path(temporary)/label;build.mkdir();(build/'model.cpp').write_bytes(path.read_bytes());(build/'bridge.cpp').write_text(NATIVE_BRIDGE)
        (build/'FastApproxMath.h').write_bytes((ROOT/'FastApproxMath.h').read_bytes());library=build/'render.dylib'
        subprocess.run(['clang++','-std=c++17','-O3','-fvisibility=hidden','-shared','-dynamiclib','-isystem',
                        '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(PROJECT.parent/'mpc-plugin-builder-sdk/framework'),
                        str(build/'bridge.cpp'),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).render;array=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_int,array,array,ctypes.c_float,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_double];libraries[label]=api
    return libraries


def generate():
    folder=ROOT/'input';folder.mkdir(parents=True,exist_ok=True)
    count=8192;records=[]
    def add(name,audio,role):
        path=folder/(name+'.wav')
        if path.exists():raise FileExistsError(path)
        audio=np.asarray(audio,dtype=np.float32);wavfile.write(path,RATE,audio)
        records.append({'file':path.name,'role':role,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    for onset in range(64):
        audio=np.zeros((count,2));audio[onset]=(.01,-.007)
        add(f'impulse_{onset:02}',audio,'training' if onset<32 else 'validation')
    for index,onset in enumerate((0,7,29,33,63,65,157,523)):
        rng=np.random.default_rng(202612150401+index);audio=rng.normal(0,.00015,(count,2));audio[:onset]=0
        add(f'quiet_noise_{onset:03}',audio,'training' if onset==0 else 'validation')
    for index,onset in enumerate((0,19,47,67,151)):
        rng=np.random.default_rng(202612150501+index);audio=rng.normal(0,.09,(count,2));audio[:onset]=0
        add(f'loud_noise_{onset:03}',audio,'nonlinear_validation')
    write_json(ROOT/'inputs.json',{'sample_rate':RATE,'frames':count,'files':records})
    for reference in (True,False):
        cases=[]
        for fatness in (0,1):
            parameters={'0':fatness,'1':0,'2':.5} if reference else {'Output':.8,'Fatness':fatness,'Color':0,'Gain':.5}
            cases.append({'name':f'F{fatness*100}','parameters':parameters})
        write_json(ROOT/f'plan-{"reference" if reference else "candidate"}.json',{'cases':cases})
    print('Generated',len(records),'fresh probes',flush=True)


def render(label,plugin,reference,block):
    output=ROOT/f'{label}-b{block}'
    if output.exists():raise FileExistsError(output)
    command=[str(HOST),'--plugin',str(plugin),'--input',str(ROOT/'input'),'--output',str(output),
             '--plan',str(ROOT/f'plan-{"reference" if reference else "candidate"}.json'),'--sample-rate',str(RATE),'--block-size',str(block)]
    with (ROOT/f'{label}-b{block}.log').open('w') as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    binary=next((plugin/'Contents/MacOS').iterdir())
    write_json(ROOT/f'provenance-{label}-b{block}.json',{'plugin':str(plugin),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
               'block_size':block,'command':command,'outputs':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in output.rglob('*.wav')}})
    print('Rendered',label,block,flush=True)


def inspect(label,block):
    rows=[]
    for onset in range(64):
        path=ROOT/f'{label}-b{block}/F0/impulse_{onset:02}.wav'
        output=wavfile.read(path)[1].astype(float)
        rows.append({'onset':onset,'diagonal_gain':output[onset,0]/.01,'first_samples':(output[onset:onset+8,0]/.01).tolist()})
    write_json(ROOT/f'diagonal-{label}-b{block}.json',rows)
    for row in rows[:8]+rows[28:35]:print(row)


def quiet_data():
    folder=ROOT/'quiet-fit-input';folder.mkdir(exist_ok=True)
    if any(folder.glob('*.wav')):raise FileExistsError(folder)
    for onset in range(32):
        audio=np.zeros((8192,2),dtype=np.float32);audio[onset]=(.0002,-.00014)
        wavfile.write(folder/f'impulse_{onset:02}.wav',RATE,audio)
    for seed,onset in ((202612150601,0),(202612150602,19),(202612150603,67)):
        rng=np.random.default_rng(seed);audio=rng.normal(0,.00003,(8192,2));audio[:onset]=0
        wavfile.write(folder/f'noise_{onset:02}.wav',RATE,audio.astype(np.float32))
    write_json(ROOT/'quiet-fit-plan.json',{'cases':[{'name':'F0','parameters':{'0':0,'1':0,'2':.5}}]})
    output=ROOT/'quiet-fit-reference-b128'
    command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(folder),'--output',str(output),'--plan',str(ROOT/'quiet-fit-plan.json'),
             '--sample-rate','44100','--block-size','128']
    with (ROOT/'quiet-fit-render.log').open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    write_json(ROOT/'quiet-fit-provenance.json',{'command':command,'inputs':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.wav')},
               'outputs':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (output/'F0').glob('*.wav')}})


def hp(frequency,q):
    w=2*np.pi*frequency/RATE;c=np.cos(w);a=np.sin(w)/(2*q)
    return np.array([(1+c)/2,-1-c,(1+c)/2,-2*c,1-a])/(1+a)


@njit(cache=True)
def linear_predict(inputs,initial,targets,gain,coefficient_mode=0,state_mode=0):
    result=np.empty_like(inputs);states=np.zeros((2,2,4));coeff=initial.copy();steps=(targets-initial)/32
    activation=len(inputs)
    for frame in range(len(inputs)):
        if abs(inputs[frame,0])>=1e-5 or abs(inputs[frame,1])>=1e-5:
            activation=(frame//64)*64;break
    if coefficient_mode:
        coeff=initial.astype(np.float32).astype(np.float64)
        steps=((targets.astype(np.float32)-initial.astype(np.float32))/np.float32(32)).astype(np.float64)
    for n in range(len(inputs)):
        phase=n-activation
        if phase<0:
            result[n]=inputs[n];continue
        if coefficient_mode==0:coeff=initial+min(phase,32)/32*(targets-initial)
        elif coefficient_mode in (1,4):
            for section in range(2):
                for k in range(5):
                    delta=np.float32(np.float32(targets[section,k])-np.float32(initial[section,k]));t=np.float32(min(phase,32)/32)
                    if coefficient_mode==1:coeff[section,k]=np.float32(np.float32(initial[section,k])+np.float32(t*delta))
                    else:coeff[section,k]=np.float32(np.float64(np.float32(initial[section,k]))+np.float64(t)*np.float64(delta))
        elif coefficient_mode==2 and phase>=32:coeff=targets.astype(np.float32).astype(np.float64)
        for channel in range(2):
            value=inputs[n,channel]
            for section in range(2):
                b0,b1,b2,a1,a2=coeff[section]
                x1,x2,y1,y2=states[channel,section]
                if state_mode==0:
                    y=b0*value+b1*x1+b2*x2-a1*y1-a2*y2
                elif state_mode==1:
                    y=np.float32(np.float32(np.float32(np.float32(np.float32(b0*value)+np.float32(b1*x1))+np.float32(b2*x2))-np.float32(a1*y1))-np.float32(a2*y2))
                else:y=np.float32(b0*value+b1*x1+b2*x2-a1*y1-a2*y2)
                states[channel,section,0]=value;states[channel,section,1]=x1;states[channel,section,2]=y;states[channel,section,3]=y1
                value=y
            result[n,channel]=value*gain
        if coefficient_mode in (2,3) and phase<32:
            for section in range(2):
                for k in range(5):coeff[section,k]=np.float32(np.float32(coeff[section,k])+np.float32(steps[section,k]))
    return result


def fit():
    files=['impulse_00.wav','impulse_01.wav','impulse_03.wav','impulse_07.wav','noise_00.wav']
    training=[]
    for name in files:
        x=wavfile.read(ROOT/'quiet-fit-input'/name)[1].astype(float)
        y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/name)[1].astype(float)
        training.append((name,x,y))
    def coefficients(p):
        initial=np.stack([hp(RATE/2-p[0],p[1])]*2)
        targets=np.stack([hp(p[2],p[3]),hp(p[4],p[5])])
        return initial,targets
    initial=np.array([100.392365,.67275813,19.529006430839,.648047319293,29.155478973414,.655063741162,1.1219815517])
    ix=np.r_[np.arange(0,128),np.arange(128,8192,8)]
    def residual(p):
        a,b=coefficients(p)
        return np.concatenate([(linear_predict(x,a,b,p[6])[ix]-y[ix]).ravel() for _,x,y in training])*1e5
    opt=least_squares(residual,initial,bounds=([50,.4,15,.4,24,.4,1.1218],[160,1.2,24,.9,36,.9,1.1222]),
                      x_scale=[100,1,20,1,30,1,1],diff_step=1e-5,max_nfev=250,ftol=1e-12,gtol=1e-10,xtol=1e-12)
    predictions=[]
    for label,p in [('baseline',initial),('physical_fit',opt.x)]:
        a,b=coefficients(p)
        for path in sorted((ROOT/'quiet-fit-input').glob('*.wav')):
            x=wavfile.read(path)[1].astype(float);y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/path.name)[1].astype(float)
            for cm,sm in ((0,0),(1,0),(2,0),(1,1),(2,1),(1,2),(2,2)):
                z=linear_predict(x,a,b,p[6],cm,sm);d=z-y
                predictions.append({'model':label,'probe':path.name,'training':path.name in files,'coefficient_mode':cm,'state_mode':sm,
                                    'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d)))})
    write_json(ROOT/'physical-fit.json',{'parameters':opt.x.tolist(),'baseline_parameters':initial.tolist(),'cost':float(opt.cost),'success':bool(opt.success),'rows':predictions})
    print('fit',opt.x.tolist(),opt.cost)
    for label in ('baseline','physical_fit'):
        for cm,sm in ((0,0),(1,0),(2,0),(1,1),(2,1),(1,2),(2,2)):
            rows=[x for x in predictions if x['model']==label and x['coefficient_mode']==cm and x['state_mode']==sm and not x['training']]
            print(label,cm,sm,'heldoutmax',max(x['max_abs_error'] for x in rows),'meanRMS',np.mean([x['rmse'] for x in rows]))


def free_coefficients(p):
    d,gap,b0=p[:3]*np.array([.001,.000001,.000001])
    initial=np.array([[b0,-2*b0,b0,2-d-gap,1-d]]*2)
    targets=[]
    for start in (3,6):
        d=p[start]*.001;gap=p[start+1]*.000001
        b0=1-d/2-gap/4+p[start+2]*.000001
        targets.append([b0,-2*b0,b0,-2+d+gap,1-d])
    return initial,np.array(targets)


def fit_free():
    physical=np.array(json.loads((ROOT/'physical-fit.json').read_text())['parameters'])
    a=hp(RATE/2-physical[0],physical[1]);p=[(1-a[4])*1000,(1+a[4]-a[3])*1e6,a[0]*1e6]
    for f,q in ((physical[2],physical[3]),(physical[4],physical[5])):
        c=hp(f,q);p.extend([(1-c[4])*1000,(1+c[3]+c[4])*1e6,0])
    p=np.array(p);gain=1.1219635009765625
    files=['impulse_00.wav','impulse_01.wav','impulse_03.wav','impulse_07.wav','noise_00.wav']
    training=[]
    for name in files:
        x=wavfile.read(ROOT/'quiet-fit-input'/name)[1].astype(float)
        y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/name)[1].astype(float)
        training.append((name,x,y))
    ix=np.r_[np.arange(0,128),np.arange(128,8192,8)]
    def residual(p):
        a,b=free_coefficients(p)
        return np.concatenate([(linear_predict(x,a,b,gain)[ix]-y[ix]).ravel() for _,x,y in training])*1e5
    opt=least_squares(residual,p,bounds=([15,150,45,3.8,5,-10,5.8,13,-10],[30,250,55,4.8,10,10,7,21,10]),
                      x_scale='jac',diff_step=1e-5,max_nfev=600,ftol=1e-13,gtol=1e-10,xtol=1e-12)
    a,b=free_coefficients(opt.x);rows=[]
    for path in sorted((ROOT/'quiet-fit-input').glob('*.wav')):
        x=wavfile.read(path)[1].astype(float);y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/path.name)[1].astype(float)
        for cm,sm in ((0,0),(1,0),(2,0),(1,1),(2,1),(1,2),(2,2)):
            z=linear_predict(x,a,b,gain,cm,sm);d=z-y
            rows.append({'probe':path.name,'training':path.name in files,'coefficient_mode':cm,'state_mode':sm,
                         'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d)))})
    write_json(ROOT/'free-fit.json',{'parameters':opt.x.tolist(),'initial_coefficients':a.tolist(),'target_coefficients':b.tolist(),
                                   'gain':gain,'cost':float(opt.cost),'success':bool(opt.success),'rows':rows})
    print('freefit',opt.x.tolist(),opt.cost,'coefficients',a.tolist(),b.tolist())
    for cm,sm in ((0,0),(1,0),(2,0),(1,1),(2,1),(1,2),(2,2)):
        r=[x for x in rows if x['coefficient_mode']==cm and x['state_mode']==sm and not x['training']]
        print(cm,sm,'heldoutmax',max(x['max_abs_error'] for x in r),'meanRMS',np.mean([x['rmse'] for x in r]))


def fit_initial():
    baseline=np.array(json.loads((ROOT/'physical-fit.json').read_text())['baseline_parameters'])
    targets=np.array([hp(baseline[2],baseline[3]),hp(baseline[4],baseline[5])])
    files=['impulse_00.wav','impulse_01.wav','impulse_03.wav','impulse_07.wav','noise_00.wav'];training=[]
    for name in files:
        x=wavfile.read(ROOT/'quiet-fit-input'/name)[1].astype(float);y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/name)[1].astype(float)
        training.append((x,y))
    ix=np.r_[np.arange(128),np.arange(128,8192,8)]
    def residual(p):
        initial=np.array([hp(RATE/2-p[0],p[1])]*2)
        return np.concatenate([(linear_predict(x,initial,targets,baseline[6])[ix]-y[ix]).ravel() for x,y in training])*1e5
    opt=least_squares(residual,baseline[:2],bounds=([50,.4],[160,1.2]),diff_step=1e-5,x_scale=[100,1],max_nfev=300,
                      ftol=1e-13,xtol=1e-13,gtol=1e-10)
    write_json(ROOT/'initial-only-fit.json',{'parameters':opt.x.tolist(),'cost':float(opt.cost),'success':bool(opt.success),'target_coefficients':targets.tolist(),
                                           'gain':float(baseline[6]),'training':files,'scope':'Only initial common near-Nyquist HP frequency/Q fitted. Settled HP/gain untouched.'})
    print('initialonly',opt.x.tolist(),opt.cost)


def fit_variants():
    original=np.array(json.loads((ROOT/'physical-fit.json').read_text())['baseline_parameters'])
    physical=np.array(json.loads((ROOT/'physical-fit.json').read_text())['parameters'])
    targets=np.array([hp(original[2],original[3]),hp(original[4],original[5])])
    files=['impulse_00.wav','impulse_01.wav','impulse_03.wav','impulse_07.wav','noise_00.wav'];training=[]
    for name in files:
        training.append((wavfile.read(ROOT/'quiet-fit-input'/name)[1].astype(float),
                         wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/name)[1].astype(float)))
    ix=np.r_[np.arange(128),np.arange(128,8192,8)];results={}
    for mode in ('separate_initial','physical_fixed_gain'):
        def residual(p):
            if mode=='separate_initial':a=np.array([hp(RATE/2-p[0],p[1]),hp(RATE/2-p[2],p[3])]);b=targets
            else:a=np.array([hp(RATE/2-p[0],p[1])]*2);b=np.array([hp(p[2],p[3]),hp(p[4],p[5])])
            return np.concatenate([(linear_predict(x,a,b,original[6])[ix]-y[ix]).ravel() for x,y in training])*1e5
        if mode=='separate_initial':
            starts=[np.tile(original[:2],2),np.array([100,.66,100,.67])];bounds=([20,.1,20,.1],[200,2,200,2]);scale=[100,1,100,1]
        else:starts=[physical[:6]];bounds=([50,.4,15,.4,24,.4],[160,1.2,24,.9,36,.9]);scale=[100,1,20,1,30,1]
        fits=[least_squares(residual,start,bounds=bounds,x_scale=scale,diff_step=1e-5,max_nfev=400,ftol=1e-13,xtol=1e-13,gtol=1e-10) for start in starts]
        opt=min(fits,key=lambda fit:fit.cost);results[mode]={'parameters':opt.x.tolist(),'cost':float(opt.cost),'gain':float(original[6])}
        print(mode,opt.x.tolist(),opt.cost)
    write_json(ROOT/'variants-fit.json',results)


def lattice():
    physical=np.array(json.loads((ROOT/'physical-fit.json').read_text())['parameters']);free=json.loads((ROOT/'free-fit.json').read_text())
    initials={'free':np.array(free['initial_coefficients']),'physical':np.array([hp(RATE/2-physical[0],physical[1])]*2),
              'nominal100':np.array([hp(RATE/2-100,2/3)]*2)}
    target_seeds={'free':np.array(free['target_coefficients']),
                  'physical':np.array([hp(physical[2],physical[3]),hp(physical[4],physical[5])])}
    training=[]
    for name in ('impulse_00.wav','impulse_03.wav','noise_00.wav'):
        x=wavfile.read(ROOT/'quiet-fit-input'/name)[1][:4096].astype(float);y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/name)[1][:4096].astype(float)
        training.append((x,y))
    gain=1.1219635009765625;results=[]
    def objective(a,b,cm,sm):
        # Jury inequalities hold for the seed and every trial endpoint.
        for c in (a,b):
            if np.any(abs(c[:,4])>=1) or np.any(1+c[:,3]+c[:,4]<=0) or np.any(1-c[:,3]+c[:,4]<=0):return 1e20
        return sum(float(np.sum((linear_predict(x,a,b,gain,cm,sm)-y)**2)) for x,y in training)
    def shifted(value,steps):
        bit=np.array([value],np.float32).view(np.int32);bit[0]+=steps;return float(bit.view(np.float32)[0])
    for (iname,a),(tname,b),cm,sm in itertools.product(initials.items(),target_seeds.items(),(1,2,3,4),(0,2)):
        a=a.astype(np.float32).astype(float);b=b.astype(np.float32).astype(float);cost=objective(a,b,cm,sm)
        for iteration in range(2):
            for section,k in ((0,3),(0,4),(1,3),(1,4)):
                old=b[section,k];best=(cost,old)
                for offset in (-2,-1,1,2):
                    trial=b.copy();trial[section,k]=shifted(old,offset);value=objective(a,trial,cm,sm)
                    if value<best[0]:best=(value,trial[section,k])
                cost=best[0];b[section,k]=best[1]
        results.append({'initial_seed':iname,'target_seed':tname,'coefficient_mode':cm,'state_mode':sm,'cost':cost,
                        'initial_coefficients':a.tolist(),'target_coefficients':b.tolist()})
    results.sort(key=lambda row:row['cost']);best=results[0];a=np.array(best['initial_coefficients']);b=np.array(best['target_coefficients']);heldout=[]
    for path in sorted((ROOT/'quiet-fit-input').glob('*.wav')):
        x=wavfile.read(path)[1].astype(float);y=wavfile.read(ROOT/'quiet-fit-reference-b128/F0'/path.name)[1].astype(float)
        z=linear_predict(x,a,b,gain,best['coefficient_mode'],best['state_mode']);d=z-y
        heldout.append({'probe':path.name,'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d)))})
    write_json(ROOT/'bounded-lattice.json',{'candidate_count':len(results),'results':results,'best_validation':heldout})
    print('best lattice',best,'max',max(x['max_abs_error'] for x in heldout),'meanRMS',np.mean([x['rmse'] for x in heldout]))


def validate_nonlinear():
    p=json.loads((ROOT/'physical-fit.json').read_text())['parameters']
    source=(ROOT/'c9f-baseline.cpp').read_text()
    assert hashlib.sha256(source.encode()).hexdigest()=='c9f234b0e621c664c11dc7223240d03d2006b8fa0e8242e31ed413c0544c5201'
    anchor='{19.529006430839, .648047319293, 29.155478973414, .655063741162, .999714312682468}'
    replacement='{'+', '.join(format(v,'.17g') for v in (p[2],p[3],p[4],p[5],20*np.log10(p[6])))+'}'
    candidate=source.replace(anchor,replacement).replace('sampleRate * .5 - 100.392365, .67275813',f'sampleRate * .5 - {p[0]:.17g}, {p[1]:.17g}')
    start=json.loads((ROOT/'initial-only-fit.json').read_text())['parameters']
    initial_only=source.replace('sampleRate * .5 - 100.392365, .67275813',f'sampleRate * .5 - {start[0]:.17g}, {start[1]:.17g}')
    variants=json.loads((ROOT/'variants-fit.json').read_text())
    q=variants['physical_fixed_gain']['parameters']
    fixed_anchor='{'+', '.join(format(v,'.17g') for v in (q[2],q[3],q[4],q[5],.999714312682468))+'}'
    fixed_gain=source.replace(anchor,fixed_anchor).replace('sampleRate * .5 - 100.392365, .67275813',f'sampleRate * .5 - {q[0]:.17g}, {q[1]:.17g}')
    v=variants['separate_initial']['parameters']
    separate=source.replace('Coefficients highpassInitial, colorStart, colorEnd;','std::array<Coefficients,2> highpassInitial; Coefficients colorStart, colorEnd;')
    separate=separate.replace('highpassInitial = highpass(sampleRate, sampleRate * .5 - 100.392365, .67275813);',
                             f'highpassInitial[0] = highpass(sampleRate, sampleRate * .5 - {v[0]:.17g}, {v[1]:.17g}); highpassInitial[1] = highpass(sampleRate, sampleRate * .5 - {v[2]:.17g}, {v[3]:.17g});')
    separate=separate.replace('? highpassInitial : highpassTarget[section]','? highpassInitial[section] : highpassTarget[section]').replace('interpolate(highpassInitial, highpassTarget[section], fraction)','interpolate(highpassInitial[section], highpassTarget[section], fraction)')
    hybrid=source.replace('std::array<Coefficients, 2> highpassTarget{};','std::array<Coefficients, 2> highpassTarget{}, highpassStartupTarget{};')
    initial_line='highpassInitial = highpass(sampleRate, sampleRate * .5 - 100.392365, .67275813);'
    hybrid=hybrid.replace(initial_line,initial_line+f'''
        highpassStartupTarget = highpassTarget;
        if (std::abs(sampleRate - 44100.0) < .5) {{
            highpassInitial = highpass(sampleRate, sampleRate * .5 - {q[0]:.17g}, {q[1]:.17g});
            highpassStartupTarget[0] = highpass(sampleRate, {q[2]:.17g}, {q[3]:.17g});
            highpassStartupTarget[1] = highpass(sampleRate, {q[4]:.17g}, {q[5]:.17g});
        }}''')
    hybrid=hybrid.replace('channel[section].c = interpolate(highpassInitial, highpassTarget[section], fraction);',
                          'channel[section].c = startupPhase < 32 ? interpolate(highpassInitial, highpassStartupTarget[section], fraction) : highpassTarget[section];')
    sources={'baseline':source,'physical_fit':candidate,'initial_only':initial_only,'separate_initial':separate,'physical_fixed_gain':fixed_gain,'hybrid_32':hybrid}
    baseline_parameters=np.array(json.loads((ROOT/'physical-fit.json').read_text())['baseline_parameters'])
    beta_parameters={}
    for beta,label in ((.125,'beta_0125'),(.25,'beta_0250'),(.5,'beta_0500'),(.75,'beta_0750')):
        blended=baseline_parameters[:6]+beta*(np.array(q)-baseline_parameters[:6]);beta_parameters[label]=blended.tolist()
        beta_anchor='{'+', '.join(format(v,'.17g') for v in (*blended[2:],.999714312682468))+'}'
        sources[label]=source.replace(anchor,beta_anchor).replace('sampleRate * .5 - 100.392365, .67275813',
                                                                f'sampleRate * .5 - {blended[0]:.17g}, {blended[1]:.17g}')
    bridge=NATIVE_BRIDGE
    rows=[];libraries={}
    with tempfile.TemporaryDirectory(prefix='fatstack-hp-validate-') as temporary:
        temporary=Path(temporary)
        for label,text in sources.items():
            folder=temporary/label;folder.mkdir();(folder/'model.cpp').write_text(text);(folder/'bridge.cpp').write_text(bridge)
            (folder/'FastApproxMath.h').write_bytes((ROOT/'FastApproxMath.h').read_bytes())
            library=folder/'render.dylib'
            subprocess.run(['clang++','-std=c++17','-O3','-fvisibility=hidden','-shared','-dynamiclib','-isystem',
                            '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(PROJECT.parent/'mpc-plugin-builder-sdk/framework'),
                            str(folder/'bridge.cpp'),'-o',str(library)],check=True)
            api=ctypes.CDLL(str(library)).render;array=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
            api.argtypes=[ctypes.c_int,array,array,ctypes.c_float,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_double];libraries[label]=api
        for path in sorted((ROOT/'input').glob('*.wav')):
            x=wavfile.read(path)[1]
            for fatness in (0,100):
                y=wavfile.read(ROOT/f'reference-b128/F{fatness}'/path.name)[1].astype(float)
                for label,api in libraries.items():
                    z=np.empty_like(x);api(len(x),x,z,fatness,0,0,128,44100);d=z.astype(float)-y
                    row={'model':label,'fatness':fatness,'probe':path.name,'max_abs_error':float(np.max(abs(d))),
                         'rmse':float(np.sqrt(np.mean(d*d))),'after_100ms_max_abs_error':float(np.max(abs(d[4410:])))}
                    if label=='baseline':
                        frozen=wavfile.read(ROOT/f'baseline-b128/F{fatness}'/path.name)[1]
                        row['vs_frozen_compiled_max_abs_error']=float(np.max(abs(z.astype(float)-frozen.astype(float))))
                    rows.append(row)
        matrix=[]
        index=json.loads((PROJECT/'measurements/sample-accuracy-2026-12-15/knee-matrix/run-index.json').read_text())
        for run in index['runs']:
            if run['sample_rate']!=44100 or run.get('kind') not in ('matrix','grid'):continue
            for manifest in sorted(Path(run['reference']).glob('*/manifest.json')):
                setting=manifest.parent.name;controls=re.fullmatch(r'F([\d.]+)_C([\d.]+)_G(-?[\d.]+)',setting)
                if controls is None:raise ValueError(setting)
                fatness,color,gain=map(float,controls.groups())
                for output in sorted(manifest.parent.glob('*.wav')):
                    x=wavfile.read(Path(run['input'])/output.name)[1];y=wavfile.read(output)[1].astype(float)
                    for label,api in libraries.items():
                        z=np.empty_like(x);api(len(x),x,z,fatness,color,gain,run['block_size'],44100);d=z.astype(float)-y
                        row={'model':label,'run':run['name'],'setting':setting,'probe':output.name,
                             'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d))),
                             'after_500ms_max_abs_error':float(np.max(abs(d[22050:]))),'after_500ms_rmse':float(np.sqrt(np.mean(d[22050:]**2)))}
                        if label=='baseline':
                            frozen=wavfile.read(Path(run['candidate'])/setting/output.name)[1]
                            row['vs_frozen_compiled_max_abs_error']=float(np.max(abs(z.astype(float)-frozen.astype(float))))
                        matrix.append(row)
        write_json(ROOT/'original-matrix-validation.json',{'scope':'Full original44.1kHz regression cases, including complete cold start and diagnostic post500ms windows. No alignment/normalization.',
                   'canonical_source_sha256':hashlib.sha256(source.encode()).hexdigest(),'prototype_source_sha256':hashlib.sha256(candidate.encode()).hexdigest(),'rows':matrix})
    write_json(ROOT/'nonlinear-validation.json',{'scope':'New files not used in quiet F0 training; same renderer ABI, full canonical nonlinear path. Local prototype source only; no production edits.',
                                               'candidate_parameters':p,'canonical_source_sha256':hashlib.sha256(source.encode()).hexdigest(),
                                               'prototype_source_sha256':hashlib.sha256(candidate.encode()).hexdigest(),'rows':rows})
    (ROOT/'physical-prototype.cpp').write_text(candidate)
    (ROOT/'initial-only-prototype.cpp').write_text(initial_only)
    for label in ('separate_initial','physical_fixed_gain','hybrid_32'):(ROOT/f'{label}-prototype.cpp').write_text(sources[label])
    for label in beta_parameters:(ROOT/f'{label}-prototype.cpp').write_text(sources[label])
    for fatness in (0,100):
        for label in libraries:
            values=[x for x in rows if x['fatness']==fatness and x['model']==label]
            print(fatness,label,'max',max(x['max_abs_error'] for x in values),'meanRMS',np.mean([x['rmse'] for x in values]))
    print('baseline helper vs frozen maximum',max(x.get('vs_frozen_compiled_max_abs_error',0) for x in rows))


def pareto():
    declaration={'canonical_source_sha256':'c9f234b0e621c664c11dc7223240d03d2006b8fa0e8242e31ed413c0544c5201',
                 'beta_values':[.125,.25,.5,.75],'blend':'Linear interpolation of initial Nyquist offset/Q and target f1/Q1/f2/Q2 between canonical and gain-fixed physical fit. Gain remains canonical.',
                 'acceptance':['Original279audio-case mean raw RMS strictly decreases.','Original279audio-case raw maximum strictly decreases.',
                               'Original279audio-case mean post500ms RMS does not increase.'],
                 'selection_scope':'Original279audio cases plus77new-file cases have been reused during development. These are selection data, not an independent final holdout.',
                 'comparison':'Complete unaligned unnormalized renders, separate named silence controls excluded from audio means.'}
    declaration_path=ROOT/'pareto-acceptance.json'
    if declaration_path.exists():raise FileExistsError(declaration_path)
    write_json(declaration_path,declaration)
    validate_nonlinear()
    matrix=json.loads((ROOT/'original-matrix-validation.json').read_text())['rows'];fresh=json.loads((ROOT/'nonlinear-validation.json').read_text())['rows']
    def summarize(label):
        rows=[row for row in matrix if row['model']==label and 'silence' not in row['probe']]
        return {'audio_cases':len(rows),'max_abs_error':max(x['max_abs_error'] for x in rows),'mean_rmse':float(np.mean([x['rmse'] for x in rows])),
                'settled_mean_rmse':float(np.mean([x['after_500ms_rmse'] for x in rows]))}
    baseline=summarize('baseline');results=[]
    for beta,label in ((.125,'beta_0125'),(.25,'beta_0250'),(.5,'beta_0500'),(.75,'beta_0750')):
        result={'beta':beta,'model':label,**summarize(label)}
        result['accepted']=(result['max_abs_error']<baseline['max_abs_error'] and result['mean_rmse']<baseline['mean_rmse']
                            and result['settled_mean_rmse']<=baseline['settled_mean_rmse'])
        result['mean_rmse_change_percent']=100*(result['mean_rmse']/baseline['mean_rmse']-1)
        result['settled_mean_rmse_change_percent']=100*(result['settled_mean_rmse']/baseline['settled_mean_rmse']-1)
        result['fresh_selection_f100']={'max_abs_error':max(x['max_abs_error'] for x in fresh if x['model']==label and x['fatness']==100),
                                       'mean_rmse':float(np.mean([x['rmse'] for x in fresh if x['model']==label and x['fatness']==100]))}
        results.append(result)
    result={'acceptance':declaration,'baseline':baseline,'results':results,'accepted_models':[x['model'] for x in results if x['accepted']],
            'recommendation':'Only a model passing all predeclared criteria may proceed to independent fresh validation; otherwise keep these blends experimental.'}
    write_json(ROOT/'pareto-results.json',result);print(json.dumps(result,indent=2))


def heldout():
    from scipy import signal
    destination=ROOT/'heldout-beta025-seed2026121511'
    destination.mkdir(parents=True,exist_ok=False)
    seed=2026121511;frames=round(1.4*RATE)+83;time=np.arange(frames)/RATE
    sources={'baseline':ROOT/'c9f-baseline.cpp','beta_0250':ROOT/'beta_0250-prototype.cpp'}
    freeze={'seed':seed,'models_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in sources.items()},
            'selected_beta':.25,'selected_before_new_data':True,'block_sizes':[32,128,512],
            'scope':'New inputs after selecting beta.25 by the predeclared Pareto rule. No fitting, alignment, gain normalization, or outlier removal.',
            'assessment':['Report full raw RMS/max and diagnostic post500ms RMS/max for every audio case.',
                          'Report silence controls separately. Check both dedicated F0 impulse amplitudes remain below0.88FS.',
                          'Evaluate lower aggregate raw mean RMS/max and nonincreasing aggregate post500ms mean RMS.']}
    write_json(destination/'MODEL-FREEZE.json',freeze)
    folder=destination/'input';folder.mkdir();records=[]
    def add(name,audio,description,silent=False):
        audio=np.asarray(audio,np.float32);path=folder/(name+'.wav');wavfile.write(path,RATE,audio)
        records.append({'file':path.name,'description':description,'silent':silent,'frames':frames,
                        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    audio=np.zeros((frames,2));audio[12]=(.0037,-.00259)
    add('impulse_0037_at_012',audio,'New amplitude0.0037 at onset12; dedicated unclipped F0 probe.')
    audio=np.zeros((frames,2));audio[64]=(.027,-.0189)
    add('impulse_027_at_064',audio,'New amplitude0.027 at onset64; dedicated unclipped F0 probe across all tested blocks.')
    rng=np.random.default_rng(seed);white=rng.normal(size=(frames,2));low=signal.sosfilt(signal.butter(3,370,fs=RATE,output='sos'),white,axis=0)
    audio=(white*.000031+low*.000073);audio[:23]=0
    add('quiet_band_noise_at_023',audio,'New quiet broadband plus low-band noise, onset23.')
    rng=np.random.default_rng(seed+1);white=rng.normal(size=(frames,2));levels=np.select([time<.237,time<.591,time<.947],[.21,.83,.37],default=1.)
    audio=white*.0184*levels[:,None];audio[:109]=0
    add('noise_steps_at_109',audio,'New independently seeded noise with three new level boundaries, onset109.')
    age=np.maximum(time-77/RATE,0);active=time>=77/RATE;attack=1-np.exp(-age*340);tail=np.exp(-age*4.3)*active
    audio=np.column_stack((.031*np.sin(2*np.pi*181*age),.27*np.cos(2*np.pi*911*age)))*(attack*tail)[:,None]
    add('stereo_keys_at_077',audio,'Unequal stereo carriers with a new smooth causal key at onset77.')
    age=np.maximum(time-211/RATE,0);active=time>=211/RATE;phase=2*np.pi*23.7*.71/np.log(2501/23.7)*(np.exp(age*np.log(2501/23.7)/.71)-1)
    envelope=(1-np.exp(-age*730))*np.exp(-age*3.7)*active
    audio=np.column_stack((.083*np.sin(phase),.061*np.sin(2*np.pi*47.9*age+.31)))*envelope[:,None]
    add('bass_and_chirp_at_211',audio,'New decaying logarithmic chirp and unequal low carrier, onset211.')
    rng=np.random.default_rng(seed+2);noise=rng.normal(size=(frames,2));low=signal.sosfilt(signal.butter(2,290,fs=RATE,output='sos'),noise,axis=0)
    audio=np.zeros((frames,2))
    for index,onset in enumerate((11/RATE,.173,.467,.819,1.13)):
        age=np.maximum(time-onset,0);active=time>=onset;env=np.exp(-age*(9.7+index))*(1-np.exp(-age*870))*active
        audio[:,0]+=.061*np.sin(2*np.pi*(61.7+index*7.3)*age)*env
        audio[:,1]+=.049*np.sin(2*np.pi*(92.3-index*3.7)*age+.41)*env
        audio+=(low*.31+noise*.023)*env[:,None]
    add('sparse_drum_bass_newseed',audio,'New procedural transient/bass sequence with independently seeded multiband noise.')
    add('digital_silence',np.zeros((frames,2)),'Named silence control, excluded from audio aggregates.',True)
    write_json(destination/'INPUTS.json',{'sample_rate':RATE,'frames':frames,'seed':seed,'files':records})
    settings=[('F0_C0',0.,0.),('F100_C0',100.,0.),('F100_C25',100.,25.),('F37.3_C43.1',37.3,43.1)]
    write_json(destination/'reference-plan.json',{'cases':[{'name':name,'parameters':{'0':f/100,'1':c/100,'2':.5}} for name,f,c in settings]})
    for block in (32,128,512):
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(folder),'--output',str(destination/f'reference-b{block}'),
                 '--plan',str(destination/'reference-plan.json'),'--sample-rate',str(RATE),'--block-size',str(block)]
        with (destination/f'reference-b{block}.log').open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
        print('Heldout reference rendered',block,flush=True)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-hp-heldout-') as temporary:
        temporary=Path(temporary);libraries={}
        for label,path in sources.items():
            build=temporary/label;build.mkdir();(build/'model.cpp').write_bytes(path.read_bytes());(build/'bridge.cpp').write_text(NATIVE_BRIDGE)
            (build/'FastApproxMath.h').write_bytes((ROOT/'FastApproxMath.h').read_bytes());library=build/'render.dylib'
            subprocess.run(['clang++','-std=c++17','-O3','-fvisibility=hidden','-shared','-dynamiclib','-isystem',
                            '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(PROJECT.parent/'mpc-plugin-builder-sdk/framework'),
                            str(build/'bridge.cpp'),'-o',str(library)],check=True)
            api=ctypes.CDLL(str(library)).render;array=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
            api.argtypes=[ctypes.c_int,array,array,ctypes.c_float,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_double];libraries[label]=api
        for block,(setting,fatness,color),record in itertools.product((32,128,512),settings,records):
            path=folder/record['file'];x=wavfile.read(path)[1];reference=wavfile.read(destination/f'reference-b{block}'/setting/path.name)[1].astype(float)
            for label,api in libraries.items():
                output=np.empty_like(x);api(frames,x,output,fatness,color,0,block,RATE);difference=output.astype(float)-reference
                rows.append({'model':label,'block_size':block,'setting':setting,'probe':path.name,'silent':record['silent'],
                             'max_abs_error':float(np.max(abs(difference))),'rmse':float(np.sqrt(np.mean(difference*difference))),
                             'post500ms_max_abs_error':float(np.max(abs(difference[22050:]))),'post500ms_rmse':float(np.sqrt(np.mean(difference[22050:]**2))),
                             'reference_peak':float(np.max(abs(reference))),'candidate_peak':float(np.max(abs(output)))})
    summaries={}
    for label in sources:
        values=[x for x in rows if x['model']==label and not x['silent']]
        summaries[label]={'audio_cases':len(values),'raw_max_abs_error':max(x['max_abs_error'] for x in values),'mean_raw_rmse':float(np.mean([x['rmse'] for x in values])),
                          'post500ms_max_abs_error':max(x['post500ms_max_abs_error'] for x in values),'post500ms_mean_rmse':float(np.mean([x['post500ms_rmse'] for x in values]))}
    original=summaries['baseline'];candidate=summaries['beta_0250'];unclipped=[x for x in rows if x['setting']=='F0_C0' and x['probe'].startswith('impulse_')]
    result={'model_freeze':freeze,'summary':summaries,'silence_cases_per_model':12,
            'dedicated_f0_impulses_unclipped':all(x['reference_peak']<.88 and x['candidate_peak']<.88 for x in unclipped),
            'aggregate_criteria_pass':candidate['raw_max_abs_error']<original['raw_max_abs_error'] and candidate['mean_raw_rmse']<original['mean_raw_rmse'] and candidate['post500ms_mean_rmse']<=original['post500ms_mean_rmse'],
            'rows':rows}
    write_json(destination/'RESULTS.json',result)
    write_json(destination/'ARTIFACT-HASHES.json',{str(path.relative_to(destination)):hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.rglob('*.wav')})
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))


def heldout_unclipped():
    destination=ROOT/'heldout-beta025-unclipped0037-supplement';destination.mkdir(parents=True,exist_ok=False)
    sources={'baseline':ROOT/'c9f-baseline.cpp','beta_0250':ROOT/'beta_0250-prototype.cpp'}
    freeze={'models_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in sources.items()},
            'scope':'Supplement added to fulfill the requested unclipped0.0037F0 path. Original onset12 clipped and remains in the84-case heldout report; no observations removed and no model changes/fitting.',
            'probe':'Signed stereo impulse amplitude0.0037/-0.00259 at onset256, a common64-frame chunk boundary in all tested blocks.',
            'block_sizes':[32,128,512],'assessment':'Check F0/C0 peak below0.88FS and report all raw/warm residuals.'}
    write_json(destination/'MODEL-FREEZE.json',freeze)
    frames=round(1.4*RATE)+83;input_audio=np.zeros((frames,2),np.float32);input_audio[256]=(.0037,-.00259)
    folder=destination/'input';folder.mkdir();path=folder/'impulse_0037_at256.wav';wavfile.write(path,RATE,input_audio)
    write_json(destination/'plan.json',{'cases':[{'name':'F0_C0','parameters':{'0':0,'1':0,'2':.5}}]})
    for block in (32,128,512):
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(folder),'--output',str(destination/f'reference-b{block}'),
                 '--plan',str(destination/'plan.json'),'--sample-rate',str(RATE),'--block-size',str(block)]
        with (destination/f'reference-b{block}.log').open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-hp-unclipped-') as temporary:
        libraries=compile_helpers(sources,temporary)
        for block in (32,128,512):
            reference=wavfile.read(destination/f'reference-b{block}/F0_C0'/path.name)[1].astype(float)
            for label,api in libraries.items():
                output=np.empty_like(input_audio);api(frames,input_audio,output,0,0,0,block,RATE);difference=output.astype(float)-reference
                rows.append({'model':label,'block_size':block,'max_abs_error':float(np.max(abs(difference))),
                             'rmse':float(np.sqrt(np.mean(difference*difference))),
                             'post500ms_max_abs_error':float(np.max(abs(difference[22050:]))),'post500ms_rmse':float(np.sqrt(np.mean(difference[22050:]**2))),
                             'reference_peak':float(np.max(abs(reference))),'candidate_peak':float(np.max(abs(output)))})
    result={'model_freeze':freeze,'unclipped':all(x['reference_peak']<.88 and x['candidate_peak']<.88 for x in rows),'rows':rows}
    write_json(destination/'RESULTS.json',result)
    write_json(destination/'ARTIFACT-HASHES.json',{str(path.relative_to(destination)):hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.rglob('*.wav')})
    print(json.dumps(result,indent=2))


def rates_regression():
    sources={'baseline':ROOT/'c9f-baseline.cpp','beta_0250':ROOT/'beta_0250-prototype.cpp'}
    index=json.loads((PROJECT/'measurements/sample-accuracy-2026-12-15/knee-matrix/run-index.json').read_text());rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-hp-rates-') as temporary:
        libraries=compile_helpers(sources,temporary)
        for run in index['runs']:
            if run.get('kind') not in ('matrix','grid'):continue
            rate=run['sample_rate'];start=round(.5*rate)
            for manifest in sorted(Path(run['reference']).glob('*/manifest.json')):
                setting=manifest.parent.name;match=re.fullmatch(r'F([\d.]+)_C([\d.]+)_G(-?[\d.]+)',setting);fatness,color,gain=map(float,match.groups())
                for output in sorted(manifest.parent.glob('*.wav')):
                    x=wavfile.read(Path(run['input'])/output.name)[1];reference=wavfile.read(output)[1].astype(float);predictions={}
                    for label,api in libraries.items():
                        z=np.empty_like(x);api(len(x),x,z,fatness,color,gain,run['block_size'],rate);predictions[label]=z
                        difference=z.astype(float)-reference
                        rows.append({'model':label,'sample_rate':rate,'block_size':run['block_size'],'setting':setting,'probe':output.name,
                                     'silent':'silence' in output.name,'max_abs_error':float(np.max(abs(difference))),
                                     'rmse':float(np.sqrt(np.mean(difference*difference))),'post500ms_max_abs_error':float(np.max(abs(difference[start:]))),
                                     'post500ms_rmse':float(np.sqrt(np.mean(difference[start:]**2)))})
                    rows[-1]['candidate_vs_baseline_max']=float(np.max(abs(predictions['beta_0250'].astype(float)-predictions['baseline'].astype(float))))
    summary={}
    for rate in (44100,48000,96000):
        summary[str(rate)]={}
        for label in sources:
            subset=[x for x in rows if x['sample_rate']==rate and x['model']==label and not x['silent']]
            summary[str(rate)][label]={'audio_cases':len(subset),'raw_max_abs_error':max(x['max_abs_error'] for x in subset),
                                       'mean_raw_rmse':float(np.mean([x['rmse'] for x in subset])),
                                       'post500ms_max_abs_error':max(x['post500ms_max_abs_error'] for x in subset),
                                       'post500ms_mean_rmse':float(np.mean([x['post500ms_rmse'] for x in subset]))}
        summary[str(rate)]['candidate_vs_baseline_max']=max(x.get('candidate_vs_baseline_max',0) for x in rows if x['sample_rate']==rate)
    write_json(ROOT/'beta025-rates-regression.json',{'scope':'Previously rendered original regression; frozen c9f and beta025 native helper, not the subsequently evolving production core.',
                                                   'models_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in sources.items()},'summary':summary,'rows':rows})
    print(json.dumps(summary,indent=2))


def report():
    fresh=json.loads((ROOT/'nonlinear-validation.json').read_text())['rows']
    matrix=json.loads((ROOT/'original-matrix-validation.json').read_text())['rows']
    physical=json.loads((ROOT/'physical-fit.json').read_text())
    variants=json.loads((ROOT/'variants-fit.json').read_text())
    models=sorted({x['model'] for x in matrix});summaries={}
    for model in models:
        audio=[x for x in matrix if x['model']==model and 'silence' not in x['probe']]
        summaries[model]={'audio_cases':len(audio),'silence_controls':sum(x['model']==model and 'silence' in x['probe'] for x in matrix),
                          'max_abs_error':max(x['max_abs_error'] for x in audio),'mean_rmse':float(np.mean([x['rmse'] for x in audio])),
                          'after_500ms_mean_rmse':float(np.mean([x['after_500ms_rmse'] for x in audio])),
                          'original_worst_case':next(x for x in audio if x['setting']=='F100_C25_G0' and x['probe']=='loud_multitone_imd.wav')}
    stability=[]
    baseline=np.array(physical['baseline_parameters']);fixed=np.r_[variants['physical_fixed_gain']['parameters'],baseline[6]]
    rates=np.unique(np.r_[np.geomspace(8000,3072000,129),44100,48000,96000,192000,384000,768000,1536000,3072000])
    stable_parameters=[('baseline',baseline),('physical_fit',np.array(physical['parameters'])),('physical_fixed_gain',fixed)]
    stable_parameters += [(label,baseline+beta*(fixed-baseline)) for beta,label in ((.125,'beta_0125'),(.25,'beta_0250'),(.5,'beta_0500'),(.75,'beta_0750'))]
    for label,p in stable_parameters:
        margin=1.;max_radius=0.
        for rate in rates:
            def design(fc,q):
                w=2*np.pi*min(fc,rate*.499999)/rate;c=np.cos(w);a=np.sin(w)/(2*q)
                return np.array([(1+c)/2,-1-c,(1+c)/2,-2*c,1-a])/(1+a)
            anchors=np.array([[p[2],p[3],p[4],p[5]],
                              [20.0950443481,.678870705121,30.0228179404,.666773486739],
                              [19.6298296477,.655865439885,30.1497347037,.674668268186]])
            lower=1 if rate>48000 else 0;knots=[44100,48000,96000];fraction=np.clip((rate-knots[lower])/(knots[lower+1]-knots[lower]),0,1)
            params=anchors[lower]+fraction*(anchors[lower+1]-anchors[lower]);initial=design(rate*.5-p[0],p[1])
            for fc,q in ((params[0],params[1]),(params[2],params[3])):
                target=design(fc,q)
                for fraction in np.linspace(0,1,33):
                    c=initial+fraction*(target-initial);a1,a2=c[3:];j=min(1-a2,1+a1+a2,1-a1+a2)
                    margin=min(margin,float(j));max_radius=max(max_radius,float(np.max(abs(np.roots([1,a1,a2])))))
        stability.append({'model':label,'sample_rates_checked':len(rates),'rate_min':8000,'rate_max':3072000,
                          'interpolation_steps_per_section':33,'minimum_jury_margin':margin,'maximum_pole_radius':max_radius,'stable':margin>0})
    superposition=json.loads((ROOT/'amplitude-superposition.json').read_text());unclipped=[x for x in superposition if x['unclipped']]
    result={'recommendation':'Keep all HP retunes experimental. Full physical retunes improve cold raw errors but regress settled residual; initial-only fits and the bounded float lattice did not solve arithmetic. The bounded32-frame hybrid preserves settled behavior but regresses original raw maximum and whole-recording RMS. No production DSP edits.',
            'baseline_source_sha256':hashlib.sha256((ROOT/'c9f-baseline.cpp').read_bytes()).hexdigest(),
            'helper_sha256':hashlib.sha256((ROOT/'FastApproxMath.h').read_bytes()).hexdigest(),
            'research_sources_sha256':{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(ROOT.glob('*prototype.cpp'))},
            'training':'Four fresh quiet impulse onsets0/1/3/7 and fresh quiet noise0; F0/C0, no compressor/limiter activity.',
            'fresh_validation':{'probe_files':77,'fatness_cases_per_file':[0,100],
                                'by_model':{m:{str(f):{'max_abs_error':max(x['max_abs_error'] for x in fresh if x['model']==m and x['fatness']==f),
                                                     'mean_rmse':float(np.mean([x['rmse'] for x in fresh if x['model']==m and x['fatness']==f]))} for f in (0,100)} for m in models}},
            'original_regression_audio_only':summaries,'stable_double_realizations':stability,
            'amplitude_superposition':{'unclipped_onset_count':len(unclipped),'max_violation':max(x['max_abs_error'] for x in unclipped),
                                       'scope':'Exact input-ratio compensated. Both complete outputs below0.88FS, F0/C0: compression and soft limiter inactive.'}}
    pareto_path=ROOT/'pareto-results.json';heldout_path=ROOT/'heldout-beta025-seed2026121511/RESULTS.json'
    if pareto_path.exists():
        result['pareto_selection']=json.loads(pareto_path.read_text())
        result['recommendation']='Beta0.25 passes the predeclared raw-max/raw-RMS/settled-mean-RMS selection criteria. Freeze it for independent validation; full physical, initial-only, and hybrid alternatives are not recommended.'
    if heldout_path.exists():
        heldout_result=json.loads(heldout_path.read_text());result['independent_heldout_summary']=heldout_result['summary']
        result['independent_heldout_aggregate_pass']=heldout_result['aggregate_criteria_pass']
        result['recommendation']='Locked beta0.25 passes both predeclared selection criteria and new seed2026121511 aggregate validation. Proceed to actual VST3/full-suite verification before production adoption; no exact-match claim. Warm maximum regresses on the new suite despite improved warm mean.'
    write_json(ROOT/'SUMMARY.json',result)
    base=summaries['baseline'];hybrid=summaries['hybrid_32']
    write_json(ROOT/'hybrid-32-verdict.json',{'verdict':'REJECT','reason':'Warm residual is preserved, but original full-recording raw maximum and mean RMS both regress.',
              'phase_rule':'Fitted initial/startup-target coefficients only at phases0..31; at32 snap to unchanged canonical target. Canonical gain always; other sample rates unchanged.',
              'baseline':base,'hybrid':hybrid,'prototype_sha256':hashlib.sha256((ROOT/'hybrid_32-prototype.cpp').read_bytes()).hexdigest()})
    text=['# Causal HP startup refinement v4','',result['recommendation'],'',
          'The canonical baseline is pinned to source `c9f234b0`; subsequent production experiments cannot change these results. The native baseline helper matches the frozen VST3 exactly on all77fresh probes; original-matrix differences are at most denormal noise1.18e-38.','',
          '## Measurements and split','',
          'Thirty-two new .0002 impulses and three quiet broadband probes isolate the F0/C0 startup path without compression or limiting. Four impulse onsets(0,1,3,7) and noise0 train bounded models. Other onsets/noise are held out. A distinct77-file set contains .01 impulses, new quiet noises, and louder noises at new onsets, each rendered atF0/F100. Every file includes its complete causal history; no alignment or fitted output normalization is applied to acceptance metrics.','',
          'Impulse feedthrough grows quadratically during the32-frame coefficient ramp and reaches its endpoint at sample32. Merely converting interpolation/state arithmetic to float does not match the reference. A bounded48-seed float-ramp/endpoint/lattice search also remains above1e-6.','',
          '| Model | Original44.1k audio cases | Raw max | Mean RMS | Post500ms mean RMS |',
          '|---|---:|---:|---:|---:|']
    for model in models:
        row=summaries[model];text.append(f"| {model} | {row['audio_cases']} | {row['max_abs_error']:.9g} | {row['mean_rmse']:.9g} | {row['after_500ms_mean_rmse']:.9g} |")
    text+=['','There are31separate named silence controls per model, excluded above. The original worst is F100/C25 loud_multitone_imd at44.1k/128. The gain-fixed physical fit reduces that case0.0632517→0.0155192FS and the global raw max to0.0319964FS; it nevertheless worsens settled mean RMS23.1%. Its fresh F100/C0 validation max improves0.0648009→0.00534505FS. These are approximation tradeoffs, not an exact coefficient discovery.','',
           '## Locked beta 0.25 and independent validation','',
           'The four predeclared blends interpolate physical frequency/Q parameters, including the initial near-Nyquist filter; gain remains canonical. Beta 0.125 and 0.25 pass selection. Beta 0.25 dominates 0.125: original raw maximum 0.0632517→0.0491412 FS, mean RMS 0.000273136→0.000221078 (−19.06%), and post-500ms mean RMS 0.000100941→0.0000979564 (−2.96%). Beta 0.5 and 0.75 fail the settled-mean requirement. All 77 earlier files and 279 original audio cases are now selection/regression data.','',
           'After freezing beta 0.25 source SHA-256 `3f6764d89ad1ee27c7dfb003ff1fce79144b5e7ad908fdde091e561404e91b61`, a new suite used seed 2026121511, seven new audio files, four control pairs, and three block sizes. Its 84 audio comparisons reduce raw maximum 0.03265375→0.02468443 FS, mean RMS 0.000350782→0.000280269 (−20.1%), and post-500ms mean RMS 0.0000371144→0.0000368798 (−0.63%). Post-500ms maximum regresses 0.00117099→0.00132686 FS. All rows and twelve separate silence controls are retained. No new data was fitted.','',
           'The intended 0.0037 impulse at onset 12 unexpectedly clips because of the startup transient; it remains in the suite. The 0.027 impulse at onset 64 is unclipped. A separately frozen supplementary 0.0037 impulse at onset 256 is also unclipped (peak 0.0289121 FS), and improves max residual 1.53254e-5→1.30609e-5 FS at every tested block size. This supplement changes neither model nor the original aggregate. See heldout-beta025-seed2026121511/ and heldout-beta025-unclipped0037-supplement/.','',
           'The bounded 32-frame hybrid is rejected: it uses the fitted initial and startup target only for phases 0..31, then snaps to the unchanged canonical target at phase 32. Original raw max regresses 0.063251674→0.063328564 FS and mean RMS 0.0002731364→0.0002734885, while post-500ms mean RMS agrees to approximately 8e-14. The small fresh-probe gain does not generalize. See hybrid-32-verdict.json.','',
           '## Precision discriminator','',
           'The same-onset .01 and .0002 reference impulses fail linear amplitude superposition even when both full outputs stay below0.88FS. At onset17 the exact input-ratio compensated mismatch is0.00043398FS; other unclipped onsets differ by2e-5..1.5e-4FS. A single double linear time-varying model therefore cannot explain both amplitudes. Float sample-state/evaluation effects, potentially including the nominally transparent C0 EQ, remain material. This experiment alone does not locate the rounding in one particular section.','',
           'All bounded physical double realizations pass strict Jury/pole checks across the recorded rate grid through3.072MHz and all33interpolation steps. This stability result does not excuse their measured settled-audio regressions.','',
           '## Reproduction and artifacts','',
           '`scripts/research_hp_startup_v4.py` provides generate/render/quiet/fit/fit-free/fit-initial/fit-variants/lattice/validate/report commands. Existing probe directories are frozen; use a fresh output root when regenerating. `c9f-baseline.cpp` and the helper header pin the baseline. `physical-prototype.cpp` and `physical_fixed_gain-prototype.cpp` are full self-contained local research source snapshots, requiring the SDK framework; no production source was changed. Metrics, manifests, and raw render checksums accompany them.','']
    (ROOT/'README.md').write_text('\n'.join(text))
    print(json.dumps({'recommendation':result['recommendation'],'stability':stability,'superposition':result['amplitude_superposition']},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('generate','render','inspect','quiet','fit','fit-free','fit-initial','fit-variants','lattice','validate','report','pareto','heldout','heldout-unclipped','rates'))
    parser.add_argument('--label',default='reference');parser.add_argument('--block',type=int,default=128)
    args=parser.parse_args()
    if args.command=='generate':generate()
    elif args.command=='render':render(args.label,REFERENCE if args.label=='reference' else CANDIDATE,args.label=='reference',args.block)
    elif args.command=='quiet':quiet_data()
    elif args.command=='fit':fit()
    elif args.command=='fit-free':fit_free()
    elif args.command=='fit-initial':fit_initial()
    elif args.command=='fit-variants':fit_variants()
    elif args.command=='lattice':lattice()
    elif args.command=='report':report()
    elif args.command=='pareto':pareto()
    elif args.command=='heldout':heldout()
    elif args.command=='heldout-unclipped':heldout_unclipped()
    elif args.command=='rates':rates_regression()
    elif args.command=='validate':validate_nonlinear()
    else:inspect(args.label,args.block)


if __name__=='__main__':main()
