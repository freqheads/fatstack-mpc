#!/usr/bin/env python3
"""Compare linked RMS detector implementations against independently rendered pairs."""
import json
import numpy as np
from scipy.optimize import least_squares
from numba import njit
from research_model import load_cases,OUT,SR

@njit(cache=True,nogil=True)
def predict_v2(linear,f,p,mode):
    threshold,attack_ms,release_ms,ratio=p
    at=1-np.exp(-1/(max(attack_ms,.001)*.001*SR));re=1-np.exp(-1/(max(release_ms,.001)*.001*SR))
    pre=10**(34*f/20);post=10**(5*f/20);out=np.zeros_like(linear);env=np.zeros(2);gain=1.
    C=10**(-.1/20);T=.9*C;S=.1*C
    for n in range(len(linear)):
        l=linear[n,0]*pre;r=linear[n,1]*pre
        if mode==0: # linked max of separate RMS detectors
            for ch in range(2):
                power=(l if ch==0 else r)**2;env[ch]+=(at if power>env[ch] else re)*(power-env[ch])
            amp=np.sqrt(max(env[0],env[1]));gain=1. if amp<=threshold else (amp/threshold)**(1/ratio-1)
        elif mode==1: # mean channel energy
            power=(l*l+r*r)*.5;env[0]+=(at if power>env[0] else re)*(power-env[0]);amp=np.sqrt(env[0]);gain=1. if amp<=threshold else (amp/threshold)**(1/ratio-1)
        elif mode==2: # max channel power, asymmetric energy smoother (prior best)
            power=max(l*l,r*r);env[0]+=(at if power>env[0] else re)*(power-env[0]);amp=np.sqrt(env[0]);gain=1. if amp<=threshold else (amp/threshold)**(1/ratio-1)
        elif mode==3: # gain-domain attack / release
            amp=max(abs(l),abs(r));desired=1. if amp<=threshold else (amp/threshold)**(1/ratio-1);gain+=(at if desired<gain else re)*(desired-gain)
        elif mode==4: # dB reduction-domain attack/release
            amp=max(abs(l),abs(r));desired=0. if amp<=threshold else (1/ratio-1)*np.log(max(amp/threshold,1e-12));env[0]+=(at if desired<env[0] else re)*(desired-env[0]);gain=np.exp(env[0])
        for ch in range(2):
            y=(l if ch==0 else r)*gain*post;ay=abs(y)
            if ay>T:y=np.sign(y)*(T+S*np.tanh((ay-T)/S))
            out[n,ch]=y
    return out

def main():
    cases=load_cases();ix=np.arange(22050,132000,32);results=[]
    for inverse in (False,True):
      data=[]
      C=10**(-.1/20);T=.9*C;S=.1*C
      for f,name,x,y in cases:
        if inverse:
            ax=abs(x);z=np.where(ax>T,np.sign(x)*(T+S*np.arctanh(np.minimum(np.maximum((ax-T)/S,0),1-3e-7))),x)
        else:z=x
        data.append((f,name,z,y))
      for mode in range(5):
        predict_v2(data[0][2],.25,np.array([1.,5.,20.,10.]),mode)
        def residual(p):return np.concatenate([(predict_v2(x,f,p,mode)[ix]-y[ix]).ravel()/np.sqrt(len(ix)*2) for f,name,x,y in data])
        fit=least_squares(residual,[.94,5.,21.,11.5],bounds=([.1,.001,.1,1.01],[4,100,1000,100]),diff_step=1e-3,max_nfev=60)
        rows=[]
        for f,name,x,y in data:
            pred=predict_v2(x,f,fit.x,mode);d=pred[22050:]-y[22050:]
            rows.append({'f':f,'probe':name,'rel_error_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y[22050:]))),'level_error_db':float(20*np.log10(np.linalg.norm(pred[22050:])/np.linalg.norm(y[22050:])))})
        row={'mode':mode,'inverse_f0_limiter':inverse,'params':dict(zip(('threshold','attack_ms','release_ms','ratio'),map(float,fit.x))),'cost':float(fit.cost),'rows':rows};results.append(row)
        print(json.dumps(row),flush=True);(OUT/'refined-fits.json').write_text(json.dumps(results,indent=2))
    print('BEST',json.dumps(min(results,key=lambda r:r['cost']),indent=2))
if __name__=='__main__':main()
