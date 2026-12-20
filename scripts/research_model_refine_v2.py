#!/usr/bin/env python3
"""Warm transient-focused dynamics identification, preserving separate music validation."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter
from scipy.optimize import least_squares
from numba import njit
from research_model import ROOT,SR

OUT=ROOT/'measurements/model-v2-2026-12-14/model/iteration2';INPUT=ROOT/'measurements/equivalence-2026-12-14/input-44100';REF=ROOT/'measurements/model-v2-2026-12-14/validation/reference-warm'

def linear(x,color):
    y=x.copy();rate=SR
    for fc,q in ((19.529006430839,.648047319293),(29.155478973414,.655063741162)):
        w=2*np.pi*fc/rate;co=np.cos(w);al=np.sin(w)/(2*q);sc=1/(1+al)
        b=np.array([(1+co)*.5,-(1+co),(1+co)*.5])*sc;a=np.array([1,-2*co*sc,(1-al)*sc]);y=lfilter(b,a,y,axis=0)
    c=color/100;freq=40.0781314+6679.16488*c**3.21940381;w=2*np.pi*freq/rate;si=np.sin(w);co=np.cos(w);A=10**((8*c)/40);al=si*np.sinh(np.log(2)/2*1.893*w/si);sc=1/(1+al/A)
    b=np.array([1+al*A,-2*co,1-al*A])*sc;a=np.array([1,-2*co*sc,(1-al/A)*sc]);y=lfilter(b,a,y,axis=0)
    return y*1.1219815517

@njit(cache=True,nogil=True)
def predict(x,f,p,mode):
    T,at_ms,re_ms,extra_ms=p
    at=1-np.exp(-1/(at_ms*.001*SR));re=1-np.exp(-1/(re_ms*.001*SR));ex=1-np.exp(-1/(max(extra_ms,.00001)*.001*SR))
    pre=10**(34*f/20);post=10**(5*f/20);C=.9885520935058594;K=.9*C;S=.1*C
    out=np.empty_like(x);env=0.;det=0.;gain=1.
    for i in range(len(x)):
        l=x[i,0]*pre;r=x[i,1]*pre;power=max(l*l,r*r)
        if mode==0:
            env+=(at if power>env else re)*(power-env)
            g=1. if env<=T*T else (env/(T*T))**(-.45)
        elif mode==1: # symmetric RMS integration plus asymmetric squared envelope
            det+=ex*(power-det);env+=(at if det>env else re)*(det-env)
            g=1. if env<=T*T else (env/(T*T))**(-.45)
        elif mode==2: # asymmetric squared envelope, then smooth gain
            env+=(at if power>env else re)*(power-env)
            desired=1. if env<=T*T else (env/(T*T))**(-.45)
            gain+=ex*(desired-gain);g=gain
        elif mode==3: # integrated energy followed by amplitude envelope
            det+=ex*(power-det);amp=np.sqrt(det);env+=(at if amp>env else re)*(amp-env)
            g=1. if env<=T else (env/T)**(-.9)
        else: # gain smoothing based on level-dependent compression
            det+=ex*(power-det);desired=1. if det<=T*T else (det/(T*T))**(-.45)
            gain+=(at if desired<gain else re)*(desired-gain);g=gain
        for ch in range(2):
            y=(l if ch==0 else r)*g*post;v=abs(y)
            if v>K:y=np.sign(y)*(K+S*np.tanh((v-K)/S))
            out[i,ch]=y
    return out

def cases():
    out=[]
    for f,c in ((0,0),(50,50),(100,100)):
      for path in sorted(INPUT.glob('*.wav')):
        if path.stem=='silence':continue
        x=wavfile.read(path)[1].astype(float);y=wavfile.read(REF/f'F{f}_C{c}_G0'/path.name)[1].astype(float)
        z=linear(np.concatenate([x,x]),c)
        ix=np.arange(0,len(x),32)
        if 'impulses' in path.stem:
            inds=np.flatnonzero(np.max(abs(x),axis=1)>.1);ix=np.unique(np.r_[ix,np.clip((inds[:,None]+np.arange(-16,256)).ravel(),0,len(x)-1)])
        if 'overload' in path.stem:
            inds=np.flatnonzero(np.diff((np.max(abs(x),axis=1)>1).astype(int))!=0);ix=np.unique(np.r_[ix,np.clip((inds[:,None]+np.arange(-16,512)).ravel(),0,len(x)-1)])
        music=path.stem.startswith('synthetic_');out.append((f/100,c,path.name,z,y,ix,music))
    return out

def rows_for(data,p,mode):
    rows=[]
    for f,c,name,x,y,ix,music in data:
        pred=predict(x,f,p,mode)[len(y):];d=pred-y;r=np.linalg.norm(y);n=np.linalg.norm(pred)
        rows.append({'fatness':f,'color':c,'probe':name,'held_out_music':music,'relative_error_db':float(20*np.log10(max(np.linalg.norm(d),1e-12)/max(r,1e-12))),'level_error_db':float(20*np.log10(max(n,1e-12)/max(r,1e-12)))})
    return rows

def main():
    OUT.mkdir(parents=True,exist_ok=True);data=cases();train=[v for v in data if not v[-1]];results=[]
    baseline=np.array([.9513081367,4.127371805,20.49388962,.01]);rows=rows_for(data,baseline,0);(OUT/'baseline.json').write_text(json.dumps({'params':baseline.tolist(),'rows':rows},indent=2))
    for mode in (0,1,2,3,4):
      def residual(p):
        params=np.r_[p,.01] if mode==0 else p
        return np.concatenate([(predict(x,f,params,mode)[len(y):][ix]-y[ix]).ravel()/(np.sqrt(len(ix)*2)*max(np.sqrt(np.mean(y*y)),.1)) for f,c,name,x,y,ix,music in train])
      p0=baseline[:3] if mode==0 else np.r_[baseline[:3],.5];lo=[.2,.01,.2] if mode==0 else [.2,.01,.2,.001];hi=[3.,100.,500.] if mode==0 else [3.,100.,500.,40.]
      fit=least_squares(residual,p0,bounds=(lo,hi),diff_step=1e-3,max_nfev=75)
      p=np.r_[fit.x,.01] if mode==0 else fit.x;rows=rows_for(data,p,mode)
      result={'mode':mode,'params':p.tolist(),'cost':float(fit.cost),'nfev':int(fit.nfev),'rows':rows,'success':bool(fit.success)};results.append(result);(OUT/'fits.json').write_text(json.dumps(results,indent=2));print(json.dumps(result),flush=True)
    print('DONE')
if __name__=='__main__':main()
