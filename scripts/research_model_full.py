#!/usr/bin/env python3
"""End-to-end independent measured-filter + compressor model prototype."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter
from scipy.optimize import least_squares
from research_model_refine import predict_v2
from research_model import ROOT,DATA,OUT

SR=44100

def hp(fc,q):
    w=2*np.pi*fc/SR;c=np.cos(w);a=np.sin(w)/(2*q);return np.array([(1+c)/2,-1-c,(1+c)/2])/(1+a),np.array([1,-2*c/(1+a),(1-a)/(1+a)])

def peak(fc,q,g):
    w=2*np.pi*fc/SR;c=np.cos(w);a=np.sin(w)/(2*q);A=10**(g/40);a0=1+a/A;return np.array([1+a*A,-2*c,1-a*A])/a0,np.array([1,-2*c/a0,(1-a/A)/a0])

def linear(x,color):
    hpfit=json.loads((ROOT/'measurements/model-v2-2026-12-14/linear/highpass_fit.json').read_text())
    colors=json.loads((ROOT/'measurements/model-v2-2026-12-14/linear/color_peak_fit.json').read_text());col=next(v for v in colors if v['color']==color)
    y=x.copy()
    for section in hpfit['highpass_sections']:
        b,a=hp(section['frequency_hz'],section['q']);y=lfilter(b,a,y,axis=0)
    b,a=peak(col['frequency_hz'],col['q'],col['gain_db']);y=lfilter(b,a,y,axis=0)
    return y*10**(hpfit['gain_db']/20)

def main():
    cases=[];ref=DATA/'renders/grid-44100-b128/reference';names=['independent_broadband_noise.wav','unequal_stereo_transients.wav','synthetic_drum_bass_loop.wav','synthetic_harmonic_pluck.wav','quiet_multitone.wav']
    for f in (.25,.5,.75):
      for name in names:
        x=wavfile.read(DATA/'input-44100'/name)[1].astype(float);y=wavfile.read(ref/f'F{int(f*100)}_C50_G0'/name)[1].astype(float)
        cases.append((f,name,linear(x,50),y))
    ix=np.arange(22050,132000,32);results=[]
    for free in (False,True):
      for mode in (0,2):
        def residual(p):
            params=p if free else np.r_[p,10.]
            return np.concatenate([(predict_v2(x,f,params,mode)[ix]-y[ix]).ravel()/np.sqrt(len(ix)*2) for f,name,x,y in cases])
        p0=[.94,5.,20.,10.] if free else [.94,5.,20.];lo=[.1,.001,.1,1.01] if free else [.1,.001,.1];hi=[4.,100.,1000.,100.] if free else [4.,100.,1000.]
        fit=least_squares(residual,p0,bounds=(lo,hi),diff_step=1e-3,max_nfev=100)
        p=fit.x if free else np.r_[fit.x,10.];rows=[]
        for f,name,x,y in cases:
            pred=predict_v2(x,f,p,mode);s=slice(22050,None);d=pred[s]-y[s]
            rows.append({'f':f,'probe':name,'relative_error_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y[s]))),'level_error_db':float(20*np.log10(np.linalg.norm(pred[s])/np.linalg.norm(y[s])))})
        result={'free_ratio':free,'mode':mode,'parameters':dict(zip(('threshold','attack_ms','release_ms','ratio'),map(float,p))),'cost':float(fit.cost),'rows':rows};results.append(result);print(json.dumps(result,indent=2),flush=True)
        (OUT/'full-model-fits.json').write_text(json.dumps(results,indent=2))
    print('BEST',json.dumps(min(results,key=lambda r:r['cost']),indent=2))
if __name__=='__main__':main()
