#!/usr/bin/env python3
"""Compare linear-threshold arithmetic with recovered makeup dB smoothing.

This uses only black-box reference audio. The automation input-filter model is
an approximation, so these are topology/arithmetic comparisons, not an exactness
certificate for the complete processor.
"""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile

from research_sample_startup import measured_linear

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'measurements/sample-accuracy-2026-12-14/startup'
CPP = r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
extern "C" void predict(size_t n, const double* linear, const double* fat,
                        double* out, double rate, int targetMode,
                        int operation, double tau, double scale) {
 float decay=static_cast<float>(std::exp(-1/(.010*rate)));
 if(rate==44100)decay=.99773406982421875f;
 if(rate==48000)decay=.997920989990234375f;
 if(rate==96000)decay=.99896240234375f;
 const double alpha=1-std::exp(-1/(tau*rate));
 float makeup=1, thresholdFloat=static_cast<float>(scale);
 double threshold=scale, envelope=0;
 constexpr double C=.9885520935058594,T=.9*C,S=.1*C;
 for(size_t i=0;i<n;++i){
  float f=static_cast<float>(fat[i]);
  float makeupTarget=1.f+39.f*f, oldMakeup=makeup;
  makeup=std::fma(decay,makeup-makeupTarget,makeupTarget);
  if(makeup==oldMakeup)makeup=makeupTarget;
  double target=std::pow(10.,-34.*double(f)/20.);
  if(targetMode==1)target=double(fatstackMath::decibels(1.f))*double(fatstackMath::decibels(-1.f-34.f*f));
  if(targetMode==2)target=fatstackMath::decibels(-34.f*f);
  if(targetMode==3)target=double(fatstackMath::decibels(-1.f-34.f*f))/double(fatstackMath::decibels(-1.f));
  target*=scale;
  if(operation==0)threshold+=alpha*(target-threshold);
  else{
   float tf=static_cast<float>(target),old=thresholdFloat;
   thresholdFloat=std::fma(decay,thresholdFloat-tf,tf);
   if(operation==1 && old==thresholdFloat)thresholdFloat=tf;
   threshold=thresholdFloat;
  }
  double level=std::max(std::abs(linear[i*2]),std::abs(linear[i*2+1]));
  envelope+=(level>envelope?.00839442:.000688977)*(level-envelope);
  double ratio=envelope/threshold;
  double reduction=ratio>1?fatstackMath::pow(static_cast<float>(ratio),-.9f):1;
  double makeupGain=double(fatstackMath::decibels(makeup))/double(fatstackMath::decibels(1.f));
  for(size_t ch=0;ch<2;++ch){
   double value=linear[i*2+ch]*makeupGain*reduction,mag=std::abs(value);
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


def main():
    header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
    with tempfile.TemporaryDirectory(prefix='fatstack-threshold-') as temp:
        temp=Path(temp);source=temp/'threshold.cpp';source.write_text(CPP)
        library=temp/'libthreshold.dylib'
        subprocess.run(['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
                        '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I',str(header.parent),str(source),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).predict
        array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,array,array,array,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_double]
        def predict(linear,targets,rate,target_mode,operation,tau=.01,scale=1.):
            linear=np.ascontiguousarray(linear,dtype=np.float64);targets=np.ascontiguousarray(targets,dtype=np.float64)
            output=np.empty_like(linear);api(len(linear),linear,targets,output,rate,target_mode,operation,tau,scale);return output
        training=[]
        for color in (0,100):
            raw=wavfile.read(OUT/f'full-noise-reference/F0_C{color}_G0/noise.wav')[1].astype(float)
            target=wavfile.read(OUT/f'full-noise-reference/F100_C{color}_G0/noise.wav')[1].astype(float)
            C=.9885520935058594;T=.9*C;S=.1*C;mag=abs(raw)
            linear=np.where(mag>T,np.sign(raw)*(T+S*np.arctanh(np.clip((mag-T)/S,0,1-1e-7))),raw)
            training.append((color,linear,target))
        automation=[];suite=ROOT/'measurements/sample-accuracy-2026-12-14/automation/suite'
        for rate in (44100,96000):
            plan=json.loads((suite/f'plan-reference-{rate}.json').read_text())['cases']
            case=next(x for x in plan if x['name']=='fatness')
            for name in ('noise.wav','stereo_tones.wav','quiet_noise.wav'):
                inputs=wavfile.read(suite/f'input-{rate}'/name)[1].astype(float)
                target=wavfile.read(suite/f'reference-{rate}/fatness'/name)[1].astype(float)
                fat=np.full(len(inputs),case['parameters']['0'],dtype=np.float64)
                for event in case['events']:fat[event['frame']:]=event['parameters']['0']
                automation.append((rate,name,measured_linear(inputs,rate,.5),fat,target,case['events']))
        rows=[]
        targets=('std_db_minus34','fast_db1_times_fast_db_minus1_minus34',
                 'fast_db_minus34','fast_db_minus1_minus34_normalized')
        operations=('double_alpha10ms','float_decay_fma_snap','float_decay_fma_without_snap')
        for target_mode,target_name in enumerate(targets):
            for operation,operation_name in enumerate(operations):
                label=target_name+'/'+operation_name
                for color,linear,target in training:
                    predicted=predict(linear,np.ones(len(linear)),96000,target_mode,operation)
                    rows.append({'kind':'training','model':label,'rate':96000,'color':color,**metrics(predicted,target)})
                for rate,name,linear,fat,target,events in automation:
                    predicted=predict(linear,fat,rate,target_mode,operation)
                    for event in events:
                        start=event['frame'];end=min(len(target),start+round(.2*rate))
                        rows.append({'kind':'automation','model':label,'rate':rate,'probe':name,'event_frame':start,
                                     **metrics(predicted[start:end],target[start:end])})
        summaries=[]
        for label in sorted({r['model'] for r in rows}):
            values=[r for r in rows if r['model']==label and r['kind']=='automation' and r['probe']!='quiet_noise.wav']
            summaries.append({'model':label,'max_abs_error':max(r['max_abs_error'] for r in values),
                              'mean_rmse':float(np.mean([r['rmse'] for r in values])),
                              'median_relative_error_db':float(np.median([r['relative_error_db'] for r in values]))})
        summaries.sort(key=lambda r:r['mean_rmse'])
        report={'scope':'Reference-derived linear startup signal and approximated static Color=50 automation input path. No audio alignment or fitted output gain.',
                'makeup':'Recovered float absolute-dB decay FMA with stagnation snap and fastapprox conversion.',
                'header_sha256':hashlib.sha256(header.read_bytes()).hexdigest(),
                'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),'summary':summaries,'rows':rows}
        (OUT/'threshold-exact-makeup-validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(summaries,indent=2))


if __name__=='__main__':main()
