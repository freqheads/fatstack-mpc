#!/usr/bin/env python3
"""Compare actual hosted plugins at explicit oversampling settings."""
import argparse, itertools, json
from pathlib import Path
import numpy as np

def spectrum(x, sr):
    # Integer-Hz probes, one-second steady-state window, coherent FFT.
    y=x[:,sr:2*sr]
    return np.sqrt(np.mean((2*np.abs(np.fft.rfft(y,axis=1))/sr)**2,axis=0))

def bins(f,sr):
    harmonic=set(range(f,sr//2,f))
    alias=set()
    for n in range(2,21):
        hz=abs((n*f+sr//2)%sr-sr//2)
        if n*f>sr/2 and 0<hz<sr/2 and hz not in harmonic:
            alias.add(hz)
    return sorted(harmonic-{f}),sorted(alias)

def db(x): return 20*np.log10(np.maximum(x,1e-7))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('reference'); p.add_argument('candidate')
    p.add_argument('--reference-name'); p.add_argument('--candidate-name')
    p.add_argument('--list',action='store_true')
    p.add_argument('--reference-params',nargs=3,default=['fatness','color','gain'])
    p.add_argument('--candidate-params',nargs=3,default=['fatness','color','gain'])
    p.add_argument('--reference-scale',type=float,default=100)
    p.add_argument('--candidate-scale',type=float,default=100)
    p.add_argument('--oversampling-param',default='oversampling')
    p.add_argument('--oversampling-values',help='JSON object mapping factor labels to actual exposed parameter values')
    p.add_argument('--candidate-fixed',default='{}',help='JSON mapping for mix, auto gain, output etc.')
    p.add_argument('--reference-fixed',default='{}')
    p.add_argument('--rates',nargs='+',type=int,default=[44100,48000,96000])
    p.add_argument('--frequencies',nargs='+',type=int,default=[3001,7001,10007,15013])
    p.add_argument('--levels',nargs='+',type=float,default=[-18,-6,-1])
    p.add_argument('--fatness',nargs='+',type=float,default=[25,75,100])
    p.add_argument('--color',nargs='+',type=float,default=[25,75])
    p.add_argument('--out',type=Path,default=Path('measurements/oversampling.json'))
    a=p.parse_args()
    from dsp_lab.hosts import load_plugin
    def load(path,name): return load_plugin(path,**({'plugin_name':name} if name else {}))
    if a.list:
        for path,name in [(a.reference,a.reference_name),(a.candidate,a.candidate_name)]:
            fx=load(path,name)
            print(path)
            for k,v in fx.parameters.items(): print(k,v,repr(getattr(fx,k)))
        return
    if not a.oversampling_values: p.error('Inspect --list and supply --oversampling-values')
    factors=json.loads(a.oversampling_values)
    if not factors: p.error('Empty factor mapping')
    def render(path,name,params,x,sr):
        fx=load(path,name)
        for k,v in params.items():
            if k not in fx.parameters: raise ValueError(k)
            setattr(fx,k,v)
            actual=getattr(fx,k)
            if isinstance(v,(int,float)) and not isinstance(v,bool):
                ok=np.isclose(float(actual),v,atol=.05,rtol=0)
            else: ok=actual==v
            if not ok: raise ValueError((k,v,actual))
        y=np.asarray(fx.process(x,sr,buffer_size=128,reset=True))
        if y.shape!=x.shape or not np.isfinite(y).all(): raise ValueError('Invalid render')
        return spectrum(y,sr)
    rows=[]
    for sr,f,level,fat,color in itertools.product(a.rates,a.frequencies,a.levels,a.fatness,a.color):
        if not 0<f<sr/2: continue
        t=np.arange(3*sr)/sr
        x=np.tile((10**(level/20)*np.sin(2*np.pi*f*t)).astype(np.float32),(2,1))
        h,b=bins(f,sr)
        if not b: continue
        rp=dict(zip(a.reference_params,[fat*a.reference_scale/100,color*a.reference_scale/100,0]))
        cp=dict(zip(a.candidate_params,[fat*a.candidate_scale/100,color*a.candidate_scale/100,0]))
        rp.update(json.loads(a.reference_fixed)); cp.update(json.loads(a.candidate_fixed))
        ref=render(a.reference,a.reference_name,rp,x,sr)
        for factor,value in factors.items():
            cand=render(a.candidate,a.candidate_name,{**cp,a.oversampling_param:value},x,sr)
            # Compare relative to fundamental to separate gain mismatch.
            r=db(ref/max(ref[f],1e-7)); c=db(cand/max(cand[f],1e-7))
            ae=float(np.sqrt(np.mean((r[b]-c[b])**2)))
            he=float(np.sqrt(np.mean((r[h]-c[h])**2))) if h else None
            rows.append(dict(rate=sr,frequency=f,level=level,fatness=fat,color=color,factor=factor,
                alias_error_db=ae,harmonic_error_db=he,fundamental_error_db=float(db(cand[f])-db(ref[f])),
                alias_bins=b,reference_alias_dbc=r[b].tolist(),candidate_alias_dbc=c[b].tolist()))
    if not rows: raise ValueError('No valid probes')
    summary={}
    for factor in factors:
        subset=[r for r in rows if r['factor']==factor]
        summary[factor]={k:float(np.sqrt(np.mean([r[k]**2 for r in subset if r[k] is not None]))) for k in ['alias_error_db','fundamental_error_db']}
        hs=[r['harmonic_error_db'] for r in subset if r['harmonic_error_db'] is not None]
        summary[factor]['harmonic_error_db']=float(np.sqrt(np.mean(np.square(hs)))) if hs else None
    ranking=sorted(summary,key=lambda k:summary[k]['alias_error_db'])
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(dict(configuration=vars(a)|{'out':str(a.out)},ranking=ranking,summary=summary,rows=rows),indent=2))
    print(json.dumps(dict(ranking=ranking,summary=summary),indent=2))
if __name__=='__main__': main()
