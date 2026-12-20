#!/usr/bin/env python3
"""Black-box sample-domain measurements of continuous Fatness startup."""
import json
from pathlib import Path
import subprocess
import numpy as np
from scipy.io import wavfile
from numba import njit
from scipy.optimize import least_squares
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'measurements/sample-accuracy-2026-12-14/startup'
HOST = ROOT / 'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
CANDIDATE = Path('/Users/cnolet/fatstack-mpc/dist/0.2.0/FATSTACK.vst3')


def render(plugin, inputs, output, plan, rate):
    subprocess.run([str(HOST), '--plugin', str(plugin), '--input', str(inputs),
                    '--output', str(output), '--plan', str(plan), '--sample-rate', str(rate)], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rate = 96000
    folder = OUT / 'continuous-input'
    folder.mkdir(exist_ok=True)
    n = np.arange(rate // 4)
    for amplitude in (0.0001, 0.001, 0.01):
        alternating = amplitude * np.where(n % 2, -1, 1)
        wavfile.write(folder / f'alternating-{amplitude:g}.wav', rate,
                      np.column_stack((alternating, alternating)).astype(np.float32))
        sine = amplitude * np.cos(2*np.pi*997*n/rate)
        wavfile.write(folder / f'cosine-{amplitude:g}.wav', rate,
                      np.column_stack((sine, sine)).astype(np.float32))
    for role, plugin in (('reference', REFERENCE), ('candidate', CANDIDATE)):
        plan = OUT / f'continuous-{role}-plan.json'
        cases=[]
        for f in (0,100):
            parameters = {'0':f/100,'1':0.,'2':.5} if role=='reference' else {'Output':.8,'Fatness':f/100,'Color':0.,'Gain':.5}
            cases.append({'name':f'F{f}_C0_G0','parameters':parameters})
        plan.write_text(json.dumps({'cases':cases},indent=2))
        render(plugin,folder,OUT/f'continuous-{role}',plan,rate)
    rows=[]
    for p in sorted(folder.glob('*.wav')):
        ref0=wavfile.read(OUT/'continuous-reference/F0_C0_G0'/p.name)[1].astype(float)
        ref1=wavfile.read(OUT/'continuous-reference/F100_C0_G0'/p.name)[1].astype(float)
        cand0=wavfile.read(OUT/'continuous-candidate/F0_C0_G0'/p.name)[1].astype(float)
        cand1=wavfile.read(OUT/'continuous-candidate/F100_C0_G0'/p.name)[1].astype(float)
        for index in (0,1,15,31,32,63,64,127,128,255,256,511,512,1023,1024,1326,2047,2048,4095,8191):
            if abs(ref0[index,0])<1e-10: continue
            rg=ref1[index,0]/ref0[index,0]
            cg=cand1[index,0]/cand0[index,0]
            rows.append({'probe':p.name,'sample':index,'reference_gain':rg,'candidate_gain':cg,
                         'reference_fraction':20*np.log10(abs(rg))/39,
                         'candidate_fraction':20*np.log10(abs(cg))/39,
                         'physical10ms_fraction':1-np.exp(-(index+1)/(.01*rate))})
    (OUT/'continuous-gain.json').write_text(json.dumps(rows,indent=2))
    for row in rows:
        if row['probe']=='alternating-0.0001.wav': print(row)


@njit(cache=True)
def color_order_predict(x, order, tau=.01, initial=40., target=6720.05073):
    rate=96000.;smooth=1-np.exp(-1/(tau*rate));freq=initial;gain=0.
    # Measured rate-specific, stable high-pass sections.
    hp=np.zeros((2,5))
    for k,(f,q) in enumerate(((19.6298296477,.655865439885),(30.1497347037,.674668268186))):
        w=2*np.pi*f/rate;co=np.cos(w);al=np.sin(w)/(2*q);sc=1/(1+al)
        hp[k]=np.array([(1+co)*.5*sc,-(1+co)*sc,(1+co)*.5*sc,-2*co*sc,(1-al)*sc])
    states=np.zeros((2,3,4));start=np.array([1.,0.,0.,0.,0.]);end=start.copy();active=False
    y=np.empty_like(x)
    for n in range(len(x)):
        freq+=smooth*(target-freq);gain+=smooth*(8-gain)
        current=np.zeros(5)
        if n%32==0 or not active:
            w=2*np.pi*freq/rate;si=np.sin(w);co=np.cos(w);amp=10**(gain/40)
            al=si*np.sinh(np.log(2)/2*1.893*w/si);sc=1/(1+al/amp)
            current=np.array([(1+al*amp)*sc,-2*co*sc,(1-al*amp)*sc,-2*co*sc,(1-al/amp)*sc])
            if n%32==0:start=end.copy();end=current.copy()
        if not active and n%64==0:
            if np.max(np.abs(x[n:min(n+64,len(x))]))>=1e-5:
                active=True;start=current.copy();end=current.copy()
        color=start+(end-start)*(n%32)/32
        for ch in range(2):
            v=x[n,ch]
            if active:
                for slot in range(3):
                    which=slot
                    if order==1:which=(2,0,1)[slot]
                    elif order==2:which=(0,2,1)[slot]
                    c=color if which==2 else hp[which]
                    s=states[ch,which]
                    z=c[0]*v+c[1]*s[0]+c[2]*s[1]-c[3]*s[2]-c[4]*s[3]
                    s[1]=s[0];s[0]=v;s[3]=s[2];s[2]=z;v=z
                v*=10**(.999444102667/20)
            y[n,ch]=v
    return y


def analyze_color():
    rows=[]
    for name in ('tone.wav','noise.wav'):
        x=wavfile.read(OUT/'color-input'/name)[1].astype(float)
        ref=wavfile.read(OUT/'color-reference/F0_C100_G0'/name)[1].astype(float)
        actual=wavfile.read(OUT/'color-candidate/F0_C100_G0'/name)[1].astype(float)
        for order in (0,1,2):
            pred=color_order_predict(x,order)
            for begin,end in ((0,len(x)),(0,4800),(4800,len(x))):
                d=pred[begin:end]-ref[begin:end]
                rows.append({'probe':name,'order':order,'begin':begin,'end':end,
                             'max':float(np.max(abs(d))),'rms':float(np.sqrt(np.mean(d*d))),
                             'relative_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(ref[begin:end]))),
                             'actual_model_max':float(np.max(abs(pred-actual)))})
    (OUT/'color-order.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps(rows,indent=2))


@njit(cache=True)
def delayed_detector_predict(linear, fatness, tau_extra, tau_control=.01, rate=96000.):
    control=1-np.exp(-1/(tau_control*rate))
    extra=1. if tau_extra<1e-7 else 1-np.exp(-1/(tau_extra*rate))
    at=1-np.exp(-1/(.00268410166739*44100));re=1-np.exp(-1/(.0329315389956*44100))
    f=0.;f2=0.;env=0.;y=np.empty_like(linear)
    C=.9885520935058594;T=.9*C;S=.1*C
    for n in range(len(linear)):
        f+=control*(fatness-f);f2+=extra*(f-f2)
        pre=10**(34*f/20);det=10**(34*f2/20);post=10**(5*f/20)
        level=max(abs(linear[n,0]),abs(linear[n,1]))*det
        env+=(at if level>env else re)*(level-env)
        comp=1. if env<=1.00194680674 else (env/1.00194680674)**(-.9)
        for ch in range(2):
            v=linear[n,ch]*pre*post*comp;av=abs(v)
            if av>T:v=np.sign(v)*(T+S*np.tanh((av-T)/S))
            y[n,ch]=v
    return y


def fit_delayed_detector():
    cases=[];C=.9885520935058594;T=.9*C;S=.1*C
    for color in (0,100):
        raw=wavfile.read(OUT/f'full-noise-reference/F0_C{color}_G0/noise.wav')[1].astype(float)
        target=wavfile.read(OUT/f'full-noise-reference/F100_C{color}_G0/noise.wav')[1].astype(float)
        ax=abs(raw);linear=np.where(ax>T,np.sign(raw)*(T+S*np.arctanh(np.clip((ax-T)/S,0,1-1e-7))),raw)
        cases.append((color,linear,target))
    ix=np.arange(0,9600,4)
    def residual(p):
        return np.concatenate([(delayed_detector_predict(x,1.,p[0],p[1])[ix]-target[ix]).ravel() for color,x,target in cases])
    fit=least_squares(residual,[.01,.01],bounds=([0.,.005],[.1,.02]),diff_step=1e-3,max_nfev=80)
    rows=[]
    for color,x,target in cases:
        for label,tau,controltau in [('current',0.,.01),('extra10ms',.01,.01),('fitted',fit.x[0],fit.x[1])]:
            pred=delayed_detector_predict(x,1.,tau,controltau)
            for end in (9600,len(x)):
                d=pred[:end]-target[:end]
                rows.append({'color':color,'model':label,'end':end,'max':float(np.max(abs(d))),
                             'rmse':float(np.sqrt(np.mean(d*d))),
                             'relative_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(target[:end])))})
    result={'extra_tau':float(fit.x[0]),'control_tau':float(fit.x[1]),'success':bool(fit.success),'rows':rows}
    (OUT/'delayed-detector-fit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))


@njit(cache=True)
def threshold_predict(linear, targets, rate, tau_threshold, mode, tau_control=.01):
    control=1-np.exp(-1/(tau_control*rate));tc=1-np.exp(-1/(max(tau_threshold,1e-8)*rate))
    at=1-np.exp(-1/(.00268410166739*44100));re=1-np.exp(-1/(.0329315389956*44100))
    f=0.;env=0.;threshold=1.00194680674;y=np.empty_like(linear)
    C=.9885520935058594;T=.9*C;S=.1*C
    for n in range(len(linear)):
        f+=control*(targets[n]-f)
        tf=targets[n] if mode==0 else f
        desired=1.00194680674*10**(-34*tf/20)
        threshold+=tc*(desired-threshold)
        level=max(abs(linear[n,0]),abs(linear[n,1]))
        env+=(at if level>env else re)*(level-env)
        comp=1. if env<=threshold else (env/threshold)**(-.9)
        for ch in range(2):
            v=linear[n,ch]*10**(39*f/20)*comp;av=abs(v)
            if av>T:v=np.sign(v)*(T+S*np.tanh((av-T)/S))
            y[n,ch]=v
    return y


def fit_threshold():
    cases=[];C=.9885520935058594;T=.9*C;S=.1*C
    for color in (0,100):
        raw=wavfile.read(OUT/f'full-noise-reference/F0_C{color}_G0/noise.wav')[1].astype(float)
        target=wavfile.read(OUT/f'full-noise-reference/F100_C{color}_G0/noise.wav')[1].astype(float)
        ax=abs(raw);linear=np.where(ax>T,np.sign(raw)*(T+S*np.arctanh(np.clip((ax-T)/S,0,1-1e-7))),raw)
        cases.append((color,linear,target))
    ix=np.arange(0,9600,4);results=[]
    for mode in (0,1):
        def residual(p):return np.concatenate([(threshold_predict(x,np.ones(len(x)),96000.,p[0],mode,p[1])[ix]-y[ix]).ravel() for _,x,y in cases])
        fit=least_squares(residual,[.01,.01003],bounds=([.00001,.005],[.1,.02]),max_nfev=70,diff_step=1e-3)
        rows=[]
        for color,x,y in cases:
            pred=threshold_predict(x,np.ones(len(x)),96000.,fit.x[0],mode,fit.x[1]);d=pred-y
            rows.append({'color':color,'max':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d))),
                         'relative_db':float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(y)))})
        results.append({'mode':mode,'threshold_tau':float(fit.x[0]),'control_tau':float(fit.x[1]),'rows':rows})
    (OUT/'threshold-model-fit.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))


def measured_linear(x,rate,color=.5):
    anchors={44100:[19.529006430839,.648047319293,29.155478973414,.655063741162,.999714312682468],
             48000:[20.0950443481,.678870705121,30.0228179404,.666773486739,.999392928179],
             96000:[19.6298296477,.655865439885,30.1497347037,.674668268186,.999444102667]}
    p=anchors[rate];y=x.copy()
    for fc,q in ((p[0],p[1]),(p[2],p[3])):
        w=2*np.pi*fc/rate;co=np.cos(w);a=np.sin(w)/(2*q)
        b=np.array([(1+co)/2,-1-co,(1+co)/2])/(1+a)
        ar=np.array([1,-2*co/(1+a),(1-a)/(1+a)])
        y=lfilter(b,ar,y,axis=0)
    fc=40.0781314+6679.16488*color**3.21940381;gain=8*color
    w=2*np.pi*fc/rate;co=np.cos(w);si=np.sin(w);A=10**(gain/40)
    a=si*np.sinh(np.log(2)/2*1.893*w/si);a0=1+a/A
    b=np.array([1+a*A,-2*co,1-a*A])/a0;ar=np.array([1,-2*co/a0,(1-a/A)/a0])
    return lfilter(b,ar,y,axis=0)*10**(p[4]/20)


def validate_automation():
    suite=ROOT/'measurements/sample-accuracy-2026-12-14/automation/suite'
    rows=[]
    for rate in (44100,96000):
        cases=json.loads((suite/f'plan-reference-{rate}.json').read_text())['cases']
        case=next(x for x in cases if x['name']=='fatness')
        for name in ('noise.wav','stereo_tones.wav','quiet_noise.wav'):
            inp=wavfile.read(suite/f'input-{rate}'/name)[1].astype(float)
            target=wavfile.read(suite/f'reference-{rate}/fatness'/name)[1].astype(float)
            old=wavfile.read(suite/f'candidate-{rate}/fatness'/name)[1].astype(float)
            linear=measured_linear(inp,rate,.5)
            fat=np.zeros(len(inp))
            for event in case['events']:fat[event['frame']:]=event['parameters']['0']
            for label,tau,control in [('old',None,None),('threshold10ms',.01,.01),('thresholdMeasured',.0100305 if rate==96000 else .009994,.01003 if rate==96000 else .009994)]:
                pred=old if tau is None else threshold_predict(linear,fat,float(rate),tau,0,control)
                for event in case['events']:
                    start=event['frame'];end=min(len(inp),start+round(rate*.2));d=pred[start:end]-target[start:end]
                    rows.append({'rate':rate,'probe':name,'model':label,'event':start,
                                 'max':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d))),
                                 'relative_db':float(20*np.log10(max(np.linalg.norm(d),1e-20)/max(np.linalg.norm(target[start:end]),1e-20)))})
    (OUT/'threshold-automation-validation.json').write_text(json.dumps(rows,indent=2))
    for rate in (44100,96000):
        for label in ('old','threshold10ms','thresholdMeasured'):
            r=[x for x in rows if x['rate']==rate and x['model']==label and x['probe']!='quiet_noise.wav']
            print(rate,label,'max',max(x['max'] for x in r),'meanRMS',np.mean([x['rmse'] for x in r]),'medianwave',np.median([x['relative_db'] for x in r]))


def render_color_experiments():
    OUT.mkdir(parents=True,exist_ok=True);rate=96000
    original=wavfile.read(ROOT/'measurements/equivalence-2026-12-14/input-96000/independent_broadband_noise.wav')[1][:rate//4]
    time=np.arange(rate//4)/rate
    for kind in ('color','full-noise'):
        folder=OUT/f'{kind}-input';folder.mkdir(exist_ok=True)
        noise=original.astype(float)*(.0001/.4 if kind=='color' else 1.)
        wavfile.write(folder/'noise.wav',rate,noise.astype(np.float32))
        if kind=='color':
            tone=1e-4*np.cos(2*np.pi*997*time)
            wavfile.write(folder/'tone.wav',rate,np.column_stack((tone,tone)).astype(np.float32))
        for role,plugin in (('reference',REFERENCE),('candidate',CANDIDATE)):
            plan=OUT/f'color-{role}-plan.json'
            cases=[]
            for fatness in (0,100):
                for color in (0,100):
                    parameters=({'0':fatness/100,'1':color/100,'2':.5} if role=='reference' else
                                {'Output':.8,'Fatness':fatness/100,'Color':color/100,'Gain':.5})
                    cases.append({'name':f'F{fatness}_C{color}_G0','parameters':parameters})
            plan.write_text(json.dumps({'cases':cases},indent=2))
            destination=OUT/f'{kind}-{role}'
            if not destination.exists():render(plugin,folder,destination,plan,rate)


if __name__=='__main__':
    import sys
    if '--analyze-color' in sys.argv:analyze_color()
    elif '--fit-delay' in sys.argv:fit_delayed_detector()
    elif '--fit-threshold' in sys.argv:fit_threshold()
    elif '--automation' in sys.argv:validate_automation()
    elif '--render-color' in sys.argv:render_color_experiments()
    else:main()
