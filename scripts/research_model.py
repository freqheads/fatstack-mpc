#!/usr/bin/env python3
"""Independent compressor-family identification from paired reference audio."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from numba import njit

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'measurements/equivalence-2026-12-14'
OUT=ROOT/'measurements/model-v2-2026-12-14/model'
SR=44100

@njit(cache=True,nogil=True)
def predict(linear,f,p,linked,detector):
    # x already includes the independently measured fixed linear path.
    threshold,attack_ms,release_ms,ratio=p
    attack=1-np.exp(-1/(max(attack_ms,.001)*.001*SR))
    release=1-np.exp(-1/(max(release_ms,.001)*.001*SR))
    pre=10**(34*f/20);post=10**(5*f/20)
    out=np.zeros_like(linear);env=np.zeros(2)
    C=10**(-.1/20);T=.9*C;S=.1*C
    for n in range(len(linear)):
        for ch in range(2):
            x=linear[n,ch]*pre
            level=max(abs(linear[n,0]),abs(linear[n,1]))*pre if linked else abs(x)
            if detector:level=level*level
            env[ch]+=(attack if level>env[ch] else release)*(level-env[ch])
            amp=np.sqrt(env[ch]) if detector else env[ch]
            comp=1. if amp<=threshold else (amp/threshold)**(1/ratio-1)
            y=x*comp*post
            ay=abs(y)
            if ay>T:y=np.sign(y)*(T+S*np.tanh((ay-T)/S))
            out[n,ch]=y
    return out

def load_cases():
    names=['independent_broadband_noise.wav','unequal_stereo_transients.wav','synthetic_drum_bass_loop.wav']
    cases=[]
    ref=DATA/'renders/grid-44100-b128/reference'
    for f in (.25,.5,.75):
        for name in names:
            base=wavfile.read(ref/'F0_C50_G0'/name)[1].astype(np.float64)
            target=wavfile.read(ref/f'F{int(f*100)}_C50_G0'/name)[1].astype(np.float64)
            cases.append((f,name,base,target))
    return cases

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    cases=load_cases();results=[]
    # Fixed offset and deterministic downsampling of objective for economical fits.
    ix=np.arange(22050,132000,32)
    for linked in (False,True):
      for detector in (False,True):
        predict(cases[0][2],.25,np.array([1.,.1,50.,10.]),linked,detector)
        def residual(p):
            return np.concatenate([(predict(x,f,p,linked,detector)[ix]-y[ix]).ravel()/np.sqrt(len(ix)*2) for f,name,x,y in cases])
        fit=least_squares(residual,[1.,.1,50.,10.],bounds=([.1,.001,.1,1.01],[4.,100.,1000.,100.]),diff_step=1e-3,max_nfev=100,verbose=1)
        rows=[]
        for f,name,x,y in cases:
            pred=predict(x,f,fit.x,linked,detector);d=pred[22050:]-y[22050:]
            rows.append({'fatness':f,'probe':name,'rmse':float(np.sqrt(np.mean(d*d))),'relative_error_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y[22050:]))),'level_error_db':float(20*np.log10(np.linalg.norm(pred[22050:])/np.linalg.norm(y[22050:])))})
        result={'parameters':dict(zip(('threshold','attack_ms','release_ms','ratio'),map(float,fit.x))),'linked':linked,'rms_detector':detector,'cost':float(fit.cost),'rows':rows,'success':bool(fit.success)}
        results.append(result);print(json.dumps(result,indent=2),flush=True)
        (OUT/'compressor-family-fits.json').write_text(json.dumps(results,indent=2))
    print('BEST',json.dumps(min(results,key=lambda r:r['cost']),indent=2))
if __name__=='__main__':main()
