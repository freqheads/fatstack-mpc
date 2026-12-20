#!/usr/bin/env python3
"""Bounded black-box comparison of global and per-process Color update phase."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/sample-accuracy-2026-12-14/color-schedule'
INPUT=OUT.parent/'automation/suite/input-96000'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATE=96000
BLOCK=128
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
using Coeff=std::array<double,5>;
float smooth(float state,float target,float decay){
 float next=std::fma(decay,state-target,target);return next==state?target:next;
}
Coeff color(double frequency,double gain){
 const double w=6.283185307179586476925286766559*std::min(frequency,96000.*.45)/96000.;
 const double sine=std::sin(w),cosine=std::cos(w),amplitude=std::pow(10.,gain/40.);
 const double alpha=sine*std::sinh(std::log(2.)/2.*1.893*w/sine),scale=1./(1.+alpha/amplitude);
 return {(1.+alpha*amplitude)*scale,-2.*cosine*scale,(1.-alpha*amplitude)*scale,
         -2.*cosine*scale,(1.-alpha/amplitude)*scale};
}
float frequency(float c){return c<=0?40.f:40.f+6680.f*fatstackMath::pow(c,3.219f);}
extern "C" void predict(size_t count,const double*input,double*output,size_t event,int local,int block,int mode){
 float fs=40.f,gs=0.f;double states[2][4]={{0}};float fstates[2][4]={{0}};
 Coeff start={1,0,0,0,0},end=start;
 size_t offset=0;
 while(offset<count){
  size_t stop=std::min(count,offset+size_t(block));
  if(offset<event)stop=std::min(stop,event);
  const float target=offset<event?.86f:.04f;
  const float ft=frequency(target),gt=8.f*target;
  for(size_t n=offset;n<stop;++n){
   fs=smooth(fs,ft,.99896240234375f);gs=smooth(gs,gt,.99896240234375f);
   const size_t phase=(local?n-offset:n)&31u;
   if(phase==0){start=end;end=color(fs,gs);}
   // All existing input probes activate the reference in the first chunk.
   if(n==0)start=end=color(fs,gs);
   Coeff current;for(size_t k=0;k<5;++k)current[k]=start[k]+double(phase)/32.*(end[k]-start[k]);
   for(size_t ch=0;ch<2;++ch){
    auto&s=states[ch];const double x=input[2*n+ch];double y;
    if(mode==0){
     y=current[0]*x+current[1]*s[0]+current[2]*s[1]-current[3]*s[2]-current[4]*s[3];
     s[1]=s[0];s[0]=x;s[3]=s[2];s[2]=y;
    }else if(mode==1){
     y=current[0]*x+s[0];s[0]=(current[1]*x-current[3]*y)+s[1];s[1]=current[2]*x-current[4]*y;
    }else if(mode==2){
     const double state=(x-current[3]*s[0])-current[4]*s[1];
     y=(current[0]*state+current[1]*s[0])+current[2]*s[1];s[1]=s[0];s[0]=state;
    }else{
     auto&f=fstates[ch];const float v=float(x),b0=float(current[0]),b1=float(current[1]),b2=float(current[2]),a1=float(current[3]),a2=float(current[4]);float z;
     if(mode==3){z=(((b0*v+b1*f[0])+b2*f[1])-a1*f[2])-a2*f[3];f[1]=f[0];f[0]=v;f[3]=f[2];f[2]=z;}
     else if(mode==4){z=b0*v+f[0];f[0]=(b1*v-a1*z)+f[1];f[1]=b2*v-a2*z;}
     else{const float state=(v-a1*f[0])-a2*f[1];z=(b0*state+b1*f[0])+b2*f[1];f[1]=f[0];f[0]=state;}
     y=z;
    }
    output[2*n+ch]=double(float(y));
   }
  }
  offset=stop;
 }
}
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frames():
    exact=int(round(1.117*RATE))
    return {'aligned':int(round(exact/64))*64,'odd':exact+7}


def plan():
    cases=[]
    for alignment,frame in frames().items():
        for baseline in (False,True):
            cases.append({'name':alignment+('_baseline' if baseline else '_color'),
                'parameters':{'0':0.,'1':0. if baseline else .86,'2':.5},
                'events':[{'frame':frame,'parameters':{'1':0. if baseline else .04}}]})
    return {'cases':cases}


def candidate_plan():
    result=plan()
    for case in result['cases']:
        p=case['parameters']
        case['parameters']={'Output':.8,'Fatness':p['0'],'Color':p['1'],'Gain':.5}
        for event in case['events']:event['parameters']={'Color':event['parameters']['1']}
    return result


def render():
    OUT.mkdir(parents=True,exist_ok=True)
    destination=OUT/'reference-96000'
    if destination.exists():raise FileExistsError(destination)
    p=OUT/'plan-reference.json';p.write_text(json.dumps(plan(),indent=2)+'\n')
    (OUT/'plan-candidate.json').write_text(json.dumps(candidate_plan(),indent=2)+'\n')
    subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(INPUT),'--output',str(destination),
        '--plan',str(p),'--sample-rate',str(RATE),'--block-size',str(BLOCK)],check=True)


def metrics(a,b):
    error=a-b
    return {'max_abs_error':float(np.max(abs(error))),'rms_error':float(np.sqrt(np.mean(error*error))),
            'relative_rms_error_db':float(20*np.log10(max(np.linalg.norm(error),1e-20)/max(np.linalg.norm(b),1e-20)))}


def analyze(realizations=False):
    OUT.mkdir(parents=True,exist_ok=True)
    if json.loads((OUT/'plan-reference.json').read_text())!=plan():
        raise ValueError('Frozen reference plan differs from the declared experiment')
    header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
    rows=[];endpoints=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-color-schedule-') as temporary:
        temporary=Path(temporary);source=temporary/'helper.cpp';source.write_text(CPP)
        library=temporary/'helper.dylib'
        command=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(header.parent),str(source),'-o',str(library)]
        subprocess.run(command,check=True)
        api=ctypes.CDLL(str(library)).predict
        api.restype=None
        array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,array,array,ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int]
        for alignment,event in frames().items():
            for name in ('quiet_noise.wav','noise.wav','stereo_tones.wav'):
                folder=OUT/'reference-96000'
                rate,baseline=wavfile.read(folder/(alignment+'_baseline')/name)
                target_rate,target=wavfile.read(folder/(alignment+'_color')/name)
                assert rate==target_rate==RATE and baseline.shape==target.shape
                baseline=np.ascontiguousarray(baseline.astype(float));target=target.astype(float)
                endpoints.append({'alignment':alignment,'probe':name,'baseline_peak':float(np.max(abs(baseline))),
                                  'color_peak':float(np.max(abs(target)))})
                labels=('DF1_double','DF2T_double','DF2_double','DF1_float','DF2T_float','DF2_float')
                for mode in (range(6) if realizations else (0,)):
                    predictions=[]
                    for local,label in enumerate(('global_32','per_host_call_32')):
                        output=np.empty_like(baseline);api(len(output),baseline,output,event,local,BLOCK,mode)
                        predictions.append(output)
                        windows={'full':(0,len(output)),'pre_event':(0,event),
                            'first_250ms':(event,min(len(output),event+RATE//4)),
                            'first_20ms':(event,min(len(output),event+RATE//50)),
                            'after_250ms':(min(len(output),event+RATE//4),len(output))}
                        for window,(begin,end) in windows.items():
                            rows.append({'alignment':alignment,'event_frame':event,'event_mod32':event%32,
                                'event_mod64':event%64,'probe':name,'model':label,'realization':labels[mode],
                                'window':window,'begin':begin,'end':end,**metrics(output[begin:end],target[begin:end])})
                    # Quantify how much the two scheduling hypotheses differ.
                    rows.append({'alignment':alignment,'event_frame':event,'probe':name,
                        'model':'hypothesis_difference','realization':labels[mode],
                        'window':'first_250ms','begin':event,'end':event+RATE//4,
                        **metrics(predictions[1][event:event+RATE//4],predictions[0][event:event+RATE//4])})
    baseline_checks=[]
    for name in ('quiet_noise.wav','noise.wav','stereo_tones.wav'):
        a=wavfile.read(OUT/'reference-96000/aligned_baseline'/name)[1]
        b=wavfile.read(OUT/'reference-96000/odd_baseline'/name)[1]
        baseline_checks.append({'probe':name,'bitwise_equal':bool(np.array_equal(a,b)),
                                **metrics(a.astype(float),b.astype(float))})
    report={'scope':'Color-only F0/G0 using existing automation audio, not holdout audio. C.86->.04. '
        'Reference C0 output with matching event splits is the separately rounded linear input; '
        'no gain normalization or time alignment. No parameters fitted.',
        'sample_rate':RATE,'host_block_size':BLOCK,'frames':frames(),
        'plan_sha256':sha(OUT/'plan-reference.json'),'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),
        'header_sha256':sha(header),'input_sha256':{p.name:sha(p) for p in INPUT.glob('*.wav')},
        'baseline_and_target_peaks':endpoints,'baseline_split_comparison':baseline_checks,
        'input_first_64_frame_peaks':{p.name:float(np.max(abs(wavfile.read(p)[1][:64]))) for p in INPUT.glob('*.wav')},
        'rows':rows}
    (OUT/('results-realizations.json' if realizations else 'results.json')).write_text(json.dumps(report,indent=2)+'\n')
    for row in rows:
        if row['window']=='first_250ms':print(json.dumps(row),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render',action='store_true');parser.add_argument('--analyze',action='store_true')
    parser.add_argument('--realizations',action='store_true')
    args=parser.parse_args()
    if args.render:render()
    if args.analyze:analyze(args.realizations)


if __name__=='__main__':main()
