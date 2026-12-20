#!/usr/bin/env python3
"""Identify linked gain dynamics using a quiet measurement channel.

Only independently generated audio and black-box reference renders are used.
The F0 output provides the filtered detector/measurement signals, cancelling
the current uncertainty in the separately identified high-pass response.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from numba import njit
from scipy.io import wavfile
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "measurements/sample-accuracy-2026-12-14/dynamics"
SR = 96000
FATS = (0, 25, 50, 75, 100)


def generate():
    folder = OUT / "input"
    folder.mkdir(parents=True, exist_ok=True)
    count = SR * 5 + 17
    t = np.arange(count) / SR
    fade = np.minimum(1., np.minimum(t / .005, np.maximum(5. - t, 0) / .005))
    levels = np.asarray([.0002, .004, .012, .035, .1, .3, .06, .008, .001, .0002])
    amplitude = levels[np.minimum((t * 2).astype(int), len(levels) - 1)]
    first = np.column_stack((amplitude * np.sin(2*np.pi*997*t), .001*np.sin(2*np.pi*313*t+.3))) * fade[:,None]
    rng = np.random.default_rng(2026121409)
    # Held-out detector stimulus: irregular signed steps, then a quiet tail.
    step = rng.choice([-.32, -.12, -.04, -.008, .008, .04, .12, .32], count // 1297 + 1)
    left = step[np.arange(count)//1297]
    left[t > 4.5] *= .001
    second = np.column_stack((left, .0012*np.sin(2*np.pi*2311*t+.7))) * fade[:,None]
    for name, audio in (("plateaus", first), ("heldout_steps", second)):
        path=folder/f"{name}.wav"
        if not path.exists(): wavfile.write(path,SR,audio.astype(np.float32))
    plan = {"cases":[{"name":f"F{f}_C0_G0","parameters":{"0":f/100,"1":0,"2":.5}} for f in FATS]}
    (OUT/"plan.json").write_text(json.dumps(plan,indent=2)+"\n")


def render():
    host=ROOT/"build-mac/FatstackRender_artefacts/Release/FatstackRender"
    destination=OUT/"reference"
    if destination.exists(): return
    subprocess.run([str(host),"--plugin","/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3",
                    "--input",str(OUT/"input"),"--output",str(destination),"--plan",str(OUT/"plan.json"),
                    "--sample-rate",str(SR),"--block-size","128","--warmup-cycles","1"],check=True)


@njit(cache=True,nogil=True)
def predict(measure, detector, parameters, mode):
    # Parameters: attack/release coefficients, gain exponent, four drive/threshold
    # ratios and four uncompressed total gains. Measurement never clips.
    attack, release, exponent = parameters[:3]
    scale = parameters[3]
    total = parameters[4]
    n=len(measure); out=np.empty(n); envelope=0.
    for i in range(n*2):
        j=i%n
        level=detector[j]
        if mode==0:
            envelope+=(attack if level>envelope else release)*(level-envelope)
            gain=1. if envelope*scale<=1. else (envelope*scale)**(-exponent)
        elif mode==1:
            # Alternative: smooth the peak with attack and decay toward zero.
            envelope=max(level,envelope*(1-release))
            gain=1. if envelope*scale<=1. else (envelope*scale)**(-exponent)
        elif mode==2:
            # Alternative: cascade two one-pole stages.
            envelope+=(attack if level>envelope else release)*(level-envelope)
            gain=1. if envelope*scale<=1. else np.exp(-exponent*np.log(envelope*scale))
        else:
            envelope+=(attack if level>envelope else release)*(level-envelope)
            # A possible detector-domain offset, kept outside the basic fit.
            gain=1. if envelope*scale<=1. else (1.+np.log(envelope*scale))**(-exponent)
        if i>=n:out[j]=measure[j]*total*gain
    return out


@njit(cache=True,nogil=True)
def predict_arithmetic(measure, detector, parameters, operation, state_scale):
    attack,release,exponent,scale,total=parameters
    decay_a=np.float32(1-attack);decay_r=np.float32(1-release)
    alpha_a=np.float32(1-decay_a);alpha_r=np.float32(1-decay_r)
    n=len(measure);out=np.empty(n);envelope=0.
    for i in range(n*2):
        j=i%n;level=np.float32(detector[j]*state_scale)
        rising=level>envelope
        alpha=alpha_a if rising else alpha_r
        decay=decay_a if rising else decay_r
        if operation==0:
            envelope+=float(alpha)*(float(level)-envelope)
        elif operation==1:
            envelope=float(np.float32(np.float32(envelope)+np.float32(alpha*np.float32(level-np.float32(envelope)))))
        elif operation==2:
            envelope=float(np.float32(np.float32(decay*np.float32(envelope))+np.float32(alpha*level)))
        elif operation==3:
            envelope=float(np.float32(np.float32(decay*np.float32(np.float32(envelope)-level))+level))
        elif operation==4:
            envelope=float(np.float32(float(decay)*float(np.float32(np.float32(envelope)-level))+float(level)))
        else:
            envelope=float(np.float32(float(alpha)*float(np.float32(level-np.float32(envelope)))+envelope))
        e=envelope/state_scale*scale
        gain=1. if e<=1 else e**(-exponent)
        if i>=n:out[j]=measure[j]*total*gain
    return out


def run_fit():
    cases=[]
    for name in ("plateaus","heldout_steps"):
        base=wavfile.read(OUT/f"reference/F0_C0_G0/{name}.wav")[1].astype(float)
        det=np.max(np.abs(base),axis=1)
        for f in FATS[1:]:
            target=wavfile.read(OUT/f"reference/F{f}_C0_G0/{name}.wav")[1].astype(float)
            cases.append((f,name,base[:,1],det,target[:,1]))
    attack=1-np.exp(-1/(.00268410166739*44100));release=1-np.exp(-1/(.0329315389956*44100))
    reports=[]
    for f in FATS[1:]:
        train=next(v for v in cases if v[0]==f and v[1]=="plateaus")
        _,name,measure,detector,target=train
        p0=np.array([attack,release,.9,10**(34*f/100/20)/1.00194680674,10**(39*f/100/20)])
        sample=np.arange(0,len(measure),4)
        # Right-channel weights remain physical, not ratio-amplified near zeros.
        def residual(p):return (predict(measure,detector,p,0)[sample]-target[sample])/.001/np.sqrt(len(sample))
        fit=least_squares(residual,p0,bounds=([.00001,.000001,.5,.1,.5],[.1,.01,1.5,100,200]),
                          x_scale="jac",diff_step=1e-4,max_nfev=100,verbose=0,
                          ftol=1e-12,xtol=1e-12,gtol=1e-12)
        rows=[]
        for fat,name,meas,det,y in cases:
            if fat!=f:continue
            for label,p in (("baseline",p0),("fitted",fit.x)):
                z=predict(meas,det,p,0);d=z-y
                rows.append({"probe":name,"mode":label,"max_abs_error":float(np.max(abs(d))),
                             "rmse":float(np.sqrt(np.mean(d*d))),
                             "relative_error_db":float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y))),
                             "level_error_db":float(20*np.log10(np.linalg.norm(z)/np.linalg.norm(y)))})
        report={"fatness":f,"parameters":dict(zip(("attack_coefficient","release_coefficient","exponent","drive_threshold_ratio","total_gain"),map(float,fit.x))),
                "baseline":p0.tolist(),"cost":float(fit.cost),"nfev":int(fit.nfev),"success":bool(fit.success),"rows":rows}
        reports.append(report)
        (OUT/"fits.json").write_text(json.dumps(reports,indent=2)+"\n")
        print(json.dumps(report),flush=True)


def static_gain():
    folder=OUT/"static-input";folder.mkdir(exist_ok=True)
    amplitudes=np.geomspace(.0001,.7,49)
    segment=int(SR*.6);n=segment*len(amplitudes);t=np.arange(n)/SR
    left=np.repeat(amplitudes,segment)*np.where(np.arange(n)%2==0,1.,-1.)
    audio=np.column_stack((left,.00025*np.sin(2*np.pi*313*t+.3))).astype(np.float32)
    path=folder/'nyquist_steps.wav'
    if not path.exists():wavfile.write(path,SR,audio)
    destination=OUT/'static-reference'
    if not destination.exists():
        host=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
        subprocess.run([str(host),'--plugin','/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3',
                        '--input',str(folder),'--output',str(destination),'--plan',str(OUT/'plan.json'),
                        '--sample-rate',str(SR),'--block-size','128','--warmup-cycles','1'],check=True)
    base=wavfile.read(destination/'F0_C0_G0/nyquist_steps.wav')[1].astype(float)
    rows=[]
    for f in FATS[1:]:
        y=wavfile.read(destination/f'F{f}_C0_G0/nyquist_steps.wav')[1].astype(float)
        for i,amplitude in enumerate(amplitudes):
            a=i*segment+int(.45*SR);b=(i+1)*segment
            measured=float(np.sum(base[a:b,1]*y[a:b,1])/np.sum(base[a:b,1]**2))
            level=float(np.median(np.abs(base[a:b,0])))
            rows.append({'fatness':f,'input_amplitude':float(amplitude),'linear_detector_level':level,
                         'measured_total_gain':measured,'input_gain_expected':float(10**(34*f/100/20))})
    fits=[]
    for f in FATS[1:]:
        data=[r for r in rows if r['fatness']==f];x=np.array([r['linear_detector_level'] for r in data]);y=np.array([r['measured_total_gain'] for r in data])
        def prediction(p):return p[0]*np.minimum(1.,np.maximum(x*p[1],1.)**(-p[2]))
        p0=[10**(39*f/100/20),10**(34*f/100/20),.9]
        fit=least_squares(lambda p:np.log(prediction(p)/y),p0,bounds=([.5,.1,.8],[200.,100.,1.]),ftol=1e-14,xtol=1e-14,gtol=1e-14,max_nfev=100)
        errors=prediction(fit.x)/y-1
        fixed=least_squares(lambda p:np.log((p[0]*np.minimum(1.,np.maximum(x*p[1],1.)**(-.9)))/y),p0[:2],bounds=([.5,.1],[200.,100.]),ftol=1e-14,xtol=1e-14,gtol=1e-14,max_nfev=100)
        fits.append({'fatness':f,'total_gain':float(fit.x[0]),'drive_threshold_ratio':float(fit.x[1]),'exponent':float(fit.x[2]),'max_relative_error':float(np.max(abs(errors))),
                     'fixed_exponent_parameters':fixed.x.tolist(),'fixed_exponent_max_relative_error':float(np.max(abs((fixed.x[0]*np.minimum(1.,np.maximum(x*fixed.x[1],1.)**(-.9)))/y-1)))})
    (OUT/'static-gain.json').write_text(json.dumps({'sample_rate':SR,'rows':rows,'fits':fits},indent=2)+'\n')
    print('STATIC',json.dumps(fits),flush=True)


def dense_gain():
    folder=OUT/'dense-gain-input';folder.mkdir(exist_ok=True)
    n=int(SR*.4);t=np.arange(n)/SR
    audio=np.column_stack((.0002*np.sin(2*np.pi*997*t+.2),.00015*np.sin(2*np.pi*313*t+.7))).astype(np.float32)
    path=folder/'quiet.wav'
    if not path.exists():wavfile.write(path,SR,audio)
    controls=np.arange(129)/128
    plan=OUT/'dense-gain-plan.json';plan.write_text(json.dumps({'cases':[{'name':f'F{i:03d}','parameters':{'0':float(f),'1':0.,'2':.5}} for i,f in enumerate(controls)]},indent=2)+'\n')
    destination=OUT/'dense-gain-reference'
    if not destination.exists():
        host=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
        subprocess.run([str(host),'--plugin','/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3',
                        '--input',str(folder),'--output',str(destination),'--plan',str(plan),
                        '--sample-rate',str(SR),'--block-size','128'],check=True)
    base=wavfile.read(destination/'F000/quiet.wav')[1].astype(float)
    s=slice(int(.3*SR),None);rows=[]
    for i,f in enumerate(controls):
        y=wavfile.read(destination/f'F{i:03d}/quiet.wav')[1].astype(float)
        gain=float(np.sum(base[s]*y[s])/np.sum(base[s]**2));residual=y[s]-base[s]*gain
        rows.append({'fatness':float(f),'gain':gain,'gain_db':float(20*np.log10(gain)),
                     'gain_error_db':float(20*np.log10(gain)-39*f),
                     'rmse_after_gain_fit':float(np.sqrt(np.mean(residual**2))),
                     'max_after_gain_fit':float(np.max(abs(residual)))})
    (OUT/'dense-gain.json').write_text(json.dumps({'sample_rate':SR,'rows':rows},indent=2)+'\n')
    print('DENSE GAIN max dB error',max(abs(r['gain_error_db']) for r in rows),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit-only",action="store_true")
    parser.add_argument("--static",action="store_true")
    parser.add_argument("--dense-gain",action="store_true")
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.dense_gain:
        dense_gain()
    elif args.static:
        if not (OUT/'plan.json').exists():generate()
        static_gain()
    else:
        if not args.fit_only:generate();render()
        run_fit()


if __name__=="__main__":main()
