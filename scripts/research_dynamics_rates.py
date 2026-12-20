#!/usr/bin/env python3
"""Identify envelope clock behavior using held-out rates and musical validation."""
from pathlib import Path
import json
import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter
from scipy.optimize import least_squares
from numba import njit
from research_model import ROOT

OUT=ROOT/'measurements/model-v2-2026-12-14/model/rate-dynamics';DATA=ROOT/'measurements/equivalence-2026-12-14'
ANCHORS={44100:[19.529006430839,.648047319293,29.155478973414,.655063741162,.999714312682468],48000:[20.0950443481,.678870705121,30.0228179404,.666773486739,.999392928179],96000:[19.6298296477,.655865439885,30.1497347037,.674668268186,.999444102667]}

def linear(x,c,sr):
    p=ANCHORS[sr];y=x.copy()
    for fc,q in ((p[0],p[1]),(p[2],p[3])):
        w=2*np.pi*fc/sr;co=np.cos(w);al=np.sin(w)/(2*q);sc=1/(1+al);b=np.array([(1+co)*.5,-(1+co),(1+co)*.5])*sc;a=np.array([1,-2*co*sc,(1-al)*sc]);y=lfilter(b,a,y,axis=0)
    c=c/100;freq=40.0781314+6679.16488*c**3.21940381;w=2*np.pi*freq/sr;si=np.sin(w);co=np.cos(w);A=10**(8*c/40);al=si*np.sinh(np.log(2)/2*1.893*w/si);sc=1/(1+al/A);b=np.array([1+al*A,-2*co,1-al*A])*sc;a=np.array([1,-2*co*sc,(1-al/A)*sc]);return lfilter(b,a,y,axis=0)*10**(p[4]/20)

@njit(cache=True,nogil=True)
def render(x,f,sr,scale):
    at=1-np.exp(-1/(.00268410166739*sr*scale));re=1-np.exp(-1/(.0329315389956*sr*scale));pre=10**(34*f/20);post=10**(5*f/20);T=1.00194680674;C=.9885520935058594;K=.9*C;S=.1*C;env=0.;out=np.empty_like(x)
    for i in range(len(x)):
        l=x[i,0]*pre;r=x[i,1]*pre;level=max(abs(l),abs(r));env+=(at if level>env else re)*(level-env);g=1. if env<=T else (env/T)**(-.9)
        for ch in range(2):
            y=(l if ch==0 else r)*g*post
            if abs(y)>K:y=np.sign(y)*(K+S*np.tanh((abs(y)-K)/S))
            out[i,ch]=y
    return out

def load(sr):
    result=[]
    for f,c in ((0,0),(50,50),(100,100)):
      for name in ['independent_broadband_noise.wav','unequal_stereo_transients.wav','overload_recovery.wav','synthetic_drum_bass_loop.wav','synthetic_harmonic_pluck.wav']:
        x=wavfile.read(DATA/f'input-{sr}'/name)[1].astype(float);y=wavfile.read(DATA/f'renders/matrix-{sr}-b128/reference'/f'F{f}_C{c}_G0'/name)[1].astype(float)
        z=linear(x,c,sr);ix=np.arange(sr//2,len(x),32);result.append((f/100,c,name,z,y,ix,name.startswith('synthetic_')))
    return result

def evaluate(data,sr,q):
    rows=[]
    for f,c,name,x,y,ix,music in data:
        p=render(x,f,sr,q);s=slice(sr//2,None);d=p[s]-y[s];rows.append({'f':f,'c':c,'probe':name,'held_out_music':music,'level_error_db':float(20*np.log10(np.linalg.norm(p[s])/np.linalg.norm(y[s]))),'relative_error_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y[s])))})
    return rows

def summary(rows):
    return {group:{'mean_absolute_level_error_db':float(np.mean([abs(v['level_error_db']) for v in rows if group=='all' or v['held_out_music']])),'mean_relative_waveform_error_db':float(np.mean([v['relative_error_db'] for v in rows if group=='all' or v['held_out_music']]))} for group in ['all','music']}

def main():
    OUT.mkdir(parents=True,exist_ok=True);reports=[]
    for sr in (48000,96000):
        data=load(sr);train=[v for v in data if not v[-1]]
        def residual(q):return np.concatenate([(render(x,f,sr,float(q[0]))[ix]-y[ix]).ravel()/(np.sqrt(len(ix)*2)*max(np.sqrt(np.mean(y*y)),.1)) for f,c,name,x,y,ix,music in train])
        fits=[]
        for initial in (1.,44100/sr):
            fit=least_squares(residual,[initial],bounds=([.2],[2.]),diff_step=1e-3,max_nfev=40);fits.append((fit.cost,fit.x[0]))
        q=float(min(fits)[1]);candidates=[]
        for label,scale in [('physical',1.),('fixed_44100',44100/sr),('fitted',q)]:
            rows=evaluate(data,sr,scale);candidates.append({'mode':label,'coefficient_scale':scale,'summary':summary(rows),'rows':rows})
        report={'sample_rate':sr,'fitted_coefficient_scale':q,'effective_detector_rate':sr*q,'candidates':candidates};reports.append(report);print(json.dumps(report),flush=True);(OUT/'results.json').write_text(json.dumps(reports,indent=2))
if __name__=='__main__':main()
