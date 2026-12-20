#!/usr/bin/env python3
"""Isolate Gain automation topology from black-box audio reference renders.

A constant F0/C50/G0 reference cancels the actual linear filter path. No output
alignment or fitted normalization is applied. Only generated audio and public
fastapprox math are used; no reference source/binary inspection.
"""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/sample-accuracy-2026-12-14/gain'
SUITE=OUT.parent/'automation/suite'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
float smooth(float state,float target,float decay){float next=std::fma(decay,state-target,target);return next==state?target:next;}
extern "C" void predict(size_t n,const double *linear,const double *fat,const double *gain,double *out,double rate,int mode){
 float decay=rate==44100?.99773406982421875f:rate==48000?.997920989990234375f:.99896240234375f;
 double control=1-std::exp(-1/(.01*rate));
 float makeup=1,threshold=1,fgain=0;
 double dgain=0,envelope=0;
 constexpr double C=.9885520935058594,T=.9*C,S=.1*C;
 const double g1=fatstackMath::decibels(1.f);
 for(size_t i=0;i<n;++i){
  const float f=float(fat[i]),g=float(gain[i]);
  const bool combined=mode==1||mode==2||mode==4||mode==5;
  const float makeupTarget=1.f+39.f*f+(combined?g:0.f);
  makeup=smooth(makeup,makeupTarget,decay);
  fgain=smooth(fgain,g,decay);dgain+=control*(double(g)-dgain);
  float thresholdTarget=std::pow(10.,(-34.*double(f)-(combined?double(g):0.))/20.);
  if(mode==2)thresholdTarget=float(std::pow(10.,-34.*double(f)/20.))*float(std::pow(10.,-double(g)/20.));
  if(mode==4)thresholdTarget=fatstackMath::decibels(-34.f*f-g);
  if(mode==5)thresholdTarget=float(g1*double(fatstackMath::decibels(-1.f-34.f*f-g)));
  threshold=smooth(threshold,thresholdTarget,decay);
  const double inGain=combined?1.:(mode>=6?double(fatstackMath::decibels(fgain)):std::pow(10.,(mode==3?double(fgain):dgain)/20.));
  const double left=linear[i*2]*inGain,right=linear[i*2+1]*inGain;
  const double level=(mode==6?std::max(std::abs(linear[i*2]),std::abs(linear[i*2+1])):std::max(std::abs(left),std::abs(right)));
  envelope+=(level>envelope?.00839442:.000688977)*(level-envelope);
  const double ratio=envelope/threshold*(mode==6?inGain:1.);
  const double reduction=ratio>1?fatstackMath::pow(float(ratio),-.9f):1.;
  const double makeupGain=double(fatstackMath::decibels(makeup))/g1;
  for(size_t ch=0;ch<2;++ch){
   double value=linear[i*2+ch]*inGain*makeupGain*reduction,mag=std::abs(value);
   if(mag>T)value=std::copysign(T+S*std::tanh((mag-T)/S),value);
   out[i*2+ch]=value;
  }
 }
}
'''


def metrics(predicted,target):
    difference=predicted-target
    return {'max_abs_error':float(np.max(abs(difference))),
            'rmse':float(np.sqrt(np.mean(difference*difference))),
            'relative_error_db':float(20*np.log10(max(np.linalg.norm(difference),1e-20)/max(np.linalg.norm(target),1e-20)))}


def render_baseline():
    OUT.mkdir(parents=True,exist_ok=True)
    plan=OUT/'baseline-plan.json'
    plan.write_text(json.dumps({'cases':[{'name':'F0_C50_G0','parameters':{'0':0.,'1':.5,'2':.5}}]},indent=2)+'\n')
    for rate in (44100,96000):
        destination=OUT/f'baseline-{rate}'
        if not destination.exists():
            subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(SUITE/f'input-{rate}'),
                            '--output',str(destination),'--plan',str(plan),'--sample-rate',str(rate)],check=True)


def main():
    render_baseline()
    header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
    names=('double_input_gain','combined_db_makeup_inverse_threshold','combined_db_makeup_split_threshold',
           'float_input_gain','combined_db_makeup_fast_threshold','combined_db_makeup_offset_fast_threshold',
           'float_fast_input_gain_outside_envelope','float_fast_input_gain')
    with tempfile.TemporaryDirectory(prefix='fatstack-gain-') as temporary:
        temporary=Path(temporary);source=temporary/'gain.cpp';source.write_text(CPP);library=temporary/'libgain.dylib'
        subprocess.run(['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
                        '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I',str(header.parent),str(source),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).predict;array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,array,array,array,array,ctypes.c_double,ctypes.c_int]
        api.restype=None
        rows=[]
        for rate in (44100,96000):
            case=next(c for c in json.loads((SUITE/f'plan-reference-{rate}.json').read_text())['cases'] if c['name']=='gain')
            for name in ('quiet_noise.wav','noise.wav','stereo_tones.wav'):
                baseline=wavfile.read(OUT/f'baseline-{rate}/F0_C50_G0'/name)[1].astype(float)
                target=wavfile.read(SUITE/f'reference-{rate}/gain'/name)[1].astype(float)
                fat=np.full(len(target),case['parameters']['0']);gain=np.full(len(target),72*(case['parameters']['2']-.5))
                for event in case['events']:
                    if '0' in event['parameters']:fat[event['frame']:]=event['parameters']['0']
                    if '2' in event['parameters']:gain[event['frame']:]=72*(event['parameters']['2']-.5)
                # Baseline probes stay below the final knee; invert it if needed.
                C=.9885520935058594;T=.9*C;S=.1*C;mag=abs(baseline)
                linear=np.where(mag>T,np.sign(baseline)*(T+S*np.arctanh(np.clip((mag-T)/S,0,1-1e-7))),baseline)
                linear=np.ascontiguousarray(linear);fat=np.ascontiguousarray(fat);gain=np.ascontiguousarray(gain)
                for mode,label in enumerate(names):
                    predicted=np.empty_like(linear);api(len(linear),linear,fat,gain,predicted,float(rate),mode)
                    for index,event in enumerate(case['events']):
                        start=event['frame'];end=min(len(target),start+round(.2*rate))
                        rows.append({'rate':rate,'probe':name,'event':index,'event_frame':start,'model':label,
                                     'baseline_max':float(np.max(abs(baseline))),**metrics(predicted[start:end],target[start:end])})
        summary=[]
        for label in names:
            for probe in ('quiet_noise.wav','noise.wav','stereo_tones.wav'):
                selected=[r for r in rows if r['model']==label and r['probe']==probe]
                summary.append({'model':label,'probe':probe,'max_abs_error':max(r['max_abs_error'] for r in selected),
                                'mean_rmse':float(np.mean([r['rmse'] for r in selected])),
                                'median_relative_error_db':float(np.median([r['relative_error_db'] for r in selected]))})
        report={'scope':'F0/C50/G0 reference-derived linear audio. Existing gain-only automation: F=.5,C=.5,G=0,-18,+18,0. No fitted parameters or output normalization.',
                'header_sha256':hashlib.sha256(header.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),
                'summary':summary,'rows':rows}
        (OUT/'gain-topology-validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
