#!/usr/bin/env python3
"""Bounded direct Color feedthrough discriminator during control changes."""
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
OUT=ROOT/'measurements/refinement-v6-2026-12-15/color-transient'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REF=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(48000,96000)
OFFSETS=(0,1,7,15,31,32,33,63,64,95,127,255,511,1023,2047,4095,8191,16383)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
def event(rate):return round(.417*rate)+7


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    for rate in RATES:
        n=event(rate)+max(OFFSETS)+257;t=np.arange(n)/rate
        base=np.column_stack((np.zeros(n),.002*np.cos(2*np.pi*997*t+.17)+.00031*np.sin(2*np.pi*173*t+.3)))
        folder=OUT/f'input-{rate}';folder.mkdir()
        wavfile.write(folder/'no_pulse.wav',rate,base.astype(np.float32))
        for offset in OFFSETS:
            x=base.copy();x[event(rate)+offset,0]=.03125
            wavfile.write(folder/f'pulse_{offset:05d}.wav',rate,x.astype(np.float32))
        cases=[]
        for name,before,after in [('C0',0.,0.),('static',.04,.04),('up',0.,.04),('down',.86,.04)]:
            cases.append({'name':name,'parameters':{'0':0.,'1':before,'2':.5},
                          'events':[{'frame':event(rate),'parameters':{'1':after}}]})
        write(OUT/f'plan-{rate}.json',{'cases':cases})
    write(OUT/'DECLARATION.json',{'purpose':'Direct differential diagonal identifies control domain and scheduling before any coefficient fit.',
        'rates':RATES,'pulse_offsets':OFFSETS,'pulse_amplitude':.03125,'frames_after_last_pulse':257,
        'right_guard':'Continuous .002/.00031 two-tone; F0, no compression/limiting expected.',
        'hypotheses':['production separate linear-Hz and gain-dB smoothers',
                      'smooth raw Color before nonlinear frequency map',
                      'linear-Hz plus linear-amplitude smoothing',
                      'coefficient-b0 smoothing instead of physical parameter smoothing'],
        'constants':'Existing public power, 10ms float decay and bandwidth1.893; no fitted output gain/delay.',
        'files':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}})


def render(rate):
    decl=json.loads((OUT/'DECLARATION.json').read_text())
    for p,h in decl['files'].items():assert sha(OUT/p)==h,p
    dest=OUT/f'reference-{rate}'
    if dest.exists():raise FileExistsError(dest)
    with (OUT/f'reference-{rate}.log').open('w') as log:
        subprocess.run([str(HOST),'--plugin',str(REF),'--input',str(OUT/f'input-{rate}'),
            '--output',str(dest),'--plan',str(OUT/f'plan-{rate}.json'),
            '--sample-rate',str(rate),'--block-size','128'],check=True,stdout=log,stderr=subprocess.STDOUT)
    write(OUT/f'render-hashes-{rate}.json',{str(p.relative_to(OUT)):sha(p) for p in dest.rglob('*') if p.is_file()})


CPP=r'''
#include "FastApproxMath.h"
#include <cmath>
#include <algorithm>
float smooth(float s,float t,float d){float n=std::fma(d,s-t,t);return n==s?t:n;}
float frequency(float c){return c<=0?40.f:40.f+6680.f*fatstackMath::pow(c,3.219f);}
double coeff(double fs,double freq,double gain,double ampOverride=0){
 double w=6.283185307179586476925286766559*std::min(freq,fs*.45)/fs;
 double a=ampOverride>0?ampOverride:std::pow(10.,gain/40.);
 double alpha=std::sin(w)*std::sinh(std::log(2.)*.5*1.893*w/std::sin(w));
 return (1+alpha*a)/(1+alpha/a);
}
extern "C" void curve(int count,double rate,int change,float before,float after,int mode,double*out){
 float d=rate==48000?.997920989990234375f:.99896240234375f;
 float f=40,g=0,c=0,amp=1,b0=1;double start=1,end=1;
 for(int n=0;n<count;++n){
  float raw=n<change?before:after;
  f=smooth(f,frequency(raw),d);g=smooth(g,8.f*raw,d);c=smooth(c,raw,d);
  amp=smooth(amp,float(std::pow(10.,(8.f*raw)/40.)),d);
  b0=smooth(b0,float(coeff(rate,frequency(raw),8.f*raw)),d);
  double next=mode==0?coeff(rate,f,g):mode==1?coeff(rate,frequency(c),8.f*c):mode==2?coeff(rate,f,g,amp):b0;
  if((n&31)==0){start=end;end=next;}
  if(n==0)start=end=next;
  out[n]=start+(end-start)*(double(n&31)/32.);
 }
}
'''


def analyze():
    (OUT/'declared-models.cpp').write_text(CPP)
    rows=[];predictions=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-color-v6-') as temp:
        library=Path(temp)/'models.dylib'
        subprocess.run(['clang++','-std=c++17','-O2','-shared','-dynamiclib','-isystem',
            '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(ROOT/'plugins/Fatstack/src'),str(OUT/'declared-models.cpp'),'-o',str(library)],check=True)
        lib=ctypes.CDLL(str(library));api=lib.curve
        array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_int,array]
        for rate in RATES:
            folder=OUT/f'reference-{rate}'
            _,zero=wavfile.read(folder/'C0/no_pulse.wav')
            for name,before in [('static',.04),('up',0.),('down',.86)]:
                _,base=wavfile.read(folder/name/'no_pulse.wav')
                count=len(base);curves=[]
                for mode in range(4):
                    z=np.empty(count);api(count,rate,event(rate),before,.04,mode,z);curves.append(z)
                for offset in OFFSETS:
                    frame=event(rate)+offset;file=f'pulse_{offset:05d}.wav'
                    _,c0=wavfile.read(folder/'C0'/file);_,colored=wavfile.read(folder/name/file)
                    denominator=float(c0[frame,0])-float(zero[frame,0])
                    numerator=float(colored[frame,0])-float(base[frame,0])
                    ratio=numerator/denominator
                    rows.append({'rate':rate,'history':name,'offset':offset,'frame':frame,
                        'reference_feedthrough_ratio':ratio,'baseline_feedthrough':denominator/.03125,
                        'reference_peak':float(np.max(abs(colored)))})
                    for mode in range(4):
                        predictions.append({'rate':rate,'history':name,'offset':offset,'mode':mode,
                            'reference':ratio,'predicted':float(curves[mode][frame]),
                            'abs_ratio_error':abs(float(curves[mode][frame])-ratio)})
    summary=[]
    for rate in RATES:
        for history in ['static','up','down']:
            for mode in range(4):
                v=[r['abs_ratio_error'] for r in predictions if r['rate']==rate and r['history']==history and r['mode']==mode]
                summary.append({'rate':rate,'history':history,'mode':mode,'mean_abs_ratio_error':float(np.mean(v)),
                                'max_abs_ratio_error':max(v)})
    write(OUT/'results.json',{'scope':'Feedthrough identification diagnostics only, not complete plugin sample agreement.',
        'no_fitting':True,'observations':rows,'predictions':predictions,'summary':summary})
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','render','analyze']);p.add_argument('--rate',type=int,choices=RATES)
    a=p.parse_args()
    if a.command=='render':
        if a.rate is None:p.error('--rate required')
        render(a.rate)
    else:globals()[a.command]()
