#!/usr/bin/env python3
"""Fit the current FATSTACK DSP model to matched reference renders."""
import argparse, json, re, time
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from numba import njit
from compare import read, SR

NAMES=["attack_ms","release_ms","tone_hz","threshold_depth","compression","drive","color_strength"]
BASE=np.array([3.,65.,1800.,.85,3.,12.,1.6])
LO=np.array([.1,5,100,0,0,0,0])
HI=np.array([100,500,12000,.99,30,60,4])
TAPS=.22*np.sinc(.22*np.arange(-16,17))*np.blackman(33)
TAPS/=TAPS.sum()

@njit(cache=True,nogil=True)
def render(x,f,c,g,p,taps):
    a=1-np.exp(-1/(p[0]*.001*SR))
    r=1-np.exp(-1/(p[1]*.001*SR))
    tone=1-np.exp(-2*np.pi*p[2]/SR)
    x=x*10**(g/20)
    out=np.empty_like(x); low=np.zeros(2); prev=np.zeros(2)
    hist=np.zeros((2,33)); cursor=0; env=0.
    for n in range(len(x)):
        peak=max(abs(x[n,0]),abs(x[n,1]))
        env+=(a if peak>env else r)*(peak-env)
        comp=1/(1+f*p[4]*max(0.,env-(1-p[3]*f)))
        drive=1+p[5]*f*f
        for k in range(2):
            low[k]+=tone*(x[n,k]-low[k])
            z=(x[n,k]+f*(c-.5)*p[6]*(x[n,k]-low[k]))*comp*drive
            for j in range(4):
                u=prev[k]+(z-prev[k])*(j+1)*.25
                hist[k,(cursor+j)%33]=u/(1+abs(u))
            prev[k]=z; wet=0.
            for j in range(33):
                wet+=taps[j]*hist[k,(cursor+3-j+33)%33]
            out[n,k]=x[n,k]+f*(wet-x[n,k])
        cursor=(cursor+4)%33
    return out

def features(x):
    # Log RMS envelope and windowed spectral magnitudes; phase-independent.
    n=1024; hop=512
    frames=np.lib.stride_tricks.sliding_window_view(x,n,axis=0)[::hop]
    rms=np.sqrt(np.mean(frames**2,axis=-1))
    spec=np.abs(np.fft.rfft(frames*np.hanning(n),axis=-1))/(n/2)
    # Average power within each frequency band, preserving level and dynamics.
    edges=[0,2,5,12,24,48,96,192,384,513]
    bands=np.stack([np.sqrt(np.sum(spec[...,a:b]**2,axis=-1)) for a,b in zip(edges[:-1],edges[1:])],axis=-1)
    return np.concatenate([np.log10(np.maximum(rms,1e-5)).ravel(),.5*np.log10(np.maximum(bands,1e-5)).ravel()])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("inputs",type=Path); ap.add_argument("reference",type=Path)
    ap.add_argument("report",type=Path); ap.add_argument("--max-evals",type=int,default=60)
    ap.add_argument("--seconds",type=float,default=3)
    ap.add_argument("--workers",type=int,default=1,help="parallel finite-difference evaluations (SciPy >=1.16)")
    args=ap.parse_args()
    if args.seconds<.1: ap.error("--seconds must be >= .1")
    if args.workers<1: ap.error("--workers must be >= 1")
    cases=[]
    inputs={}
    for folder in sorted(args.reference.iterdir()):
        m=re.fullmatch(r"F(\d+(?:\.\d+)?)_C(\d+(?:\.\d+)?)_G([+-]?\d+(?:\.\d+)?)",folder.name)
        if not m or not folder.is_dir(): continue
        f,c,g=map(float,m.groups())
        if not (0<=f<=100 and 0<=c<=100): raise ValueError(folder)
        for ref in sorted(folder.glob("*.wav")):
            if ref.name not in inputs: inputs[ref.name]=read(args.inputs/ref.name)
            x,y=inputs[ref.name],read(ref)
            n=min(len(x),len(y),int(args.seconds*SR))
            if n<2048: raise ValueError(ref)
            cases.append((str(ref),x[:n],f/100,c/100,g,features(y[:n])))
    if len(cases)<2: raise ValueError("Need at least two matched reference WAVs")
    # Hold out every fifth case; deterministic, not a substitute for unseen music.
    train=[v for i,v in enumerate(cases) if i%5!=0]
    test=[v for i,v in enumerate(cases) if i%5==0]
    def residual(p,group):
        return np.concatenate([(features(render(x,f,c,g,p,TAPS))-target)/np.sqrt(target.size) for _,x,f,c,g,target in group])
    def score(p,group):
        return float(np.sqrt(np.mean(residual(p,group)**2)))
    # Compile once before worker threads enter the shared renderer.
    render(train[0][1],train[0][2],train[0][3],train[0][4],BASE,TAPS)
    started=time.perf_counter()
    print(f"Fitting {len(train)} training / {len(test)} holdout cases with {args.workers} worker(s)",flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) if args.workers>1 else nullcontext() as executor:
        kw={"workers":executor.map} if executor is not None else {}
        fit=least_squares(lambda p:residual(p,train),BASE,bounds=(LO,HI),x_scale="jac",diff_step=1e-3,max_nfev=args.max_evals,verbose=2,**kw)
    report=dict(coefficients=dict(zip(NAMES,map(float,fit.x))),baseline=dict(zip(NAMES,map(float,BASE))),train_before=score(BASE,train),train_after=score(fit.x,train),holdout_before=score(BASE,test),holdout_after=score(fit.x,test),train_cases=len(train),holdout_cases=len(test),converged=bool(fit.success),message=fit.message)
    report.update(nfev=int(fit.nfev),njev=int(fit.njev),workers=args.workers,elapsed_seconds=time.perf_counter()-started,sample_rate=SR,seconds_per_probe=args.seconds)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
