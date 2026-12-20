#!/usr/bin/env python3
"""Phase-sensitive linear identification using independently rendered audio."""
import argparse
import ctypes
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np
from numba import njit
from scipy.io import wavfile
from scipy.optimize import least_squares


ROOT = Path('measurements/sample-accuracy-2026-12-14/linear')
FREQUENCIES = np.unique(np.r_[np.arange(8, 201, 2), np.arange(204, 1001, 8),
                              np.round(np.geomspace(1100, 20000, 96) * 4) / 4])


def generate(rate):
    folder = ROOT / f'input-{rate}'
    folder.mkdir(parents=True, exist_ok=True)
    n = 4 * rate
    time = np.arange(n) / rate
    rng = np.random.default_rng(867540)
    phases = rng.uniform(-np.pi, np.pi, (len(FREQUENCIES), 2))
    x = np.zeros((n, 2))
    for frequency, phase in zip(FREQUENCIES, phases):
        x += np.cos(2 * np.pi * frequency * time[:, None] + phase)
    x /= np.max(abs(x))
    for peak in (.02, .2):
        wavfile.write(folder / f'periodic_multitone_{peak:g}.wav', rate, (x * peak).astype('float32'))
    (folder/'manifest.json').write_text(json.dumps({'sample_rate':rate,'frames':n,'periodic_seconds':4,
        'seed':867540,'frequencies_hz':FREQUENCIES.tolist(),'peaks':[.02,.2]},indent=2)+'\n')
    return folder


def render(rate):
    inputs = generate(rate)
    plan = ROOT / f'plan-{rate}.json'
    plan.write_text(json.dumps({'cases':[{'name':f'F0_C{c}_G0','parameters':{'0':0,'1':c/100,'2':.5}}
                                        for c in (0,25,50,75,100)]},indent=2)+'\n')
    subprocess.run([str(Path('build-mac/FatstackRender_artefacts/Release/FatstackRender').resolve()),
        '--plugin','/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3','--input',str(inputs.resolve()),
        '--output',str((ROOT/f'reference-{rate}').resolve()),'--plan',str(plan.resolve()),
        '--sample-rate',str(rate),'--warmup-cycles','2'],check=True)


def coefficients(parameters):
    d1, v1, d2, v2, gain = parameters
    sections = []
    for damping, dc in ((d1/1000,v1/1e6),(d2/1000,v2/1e6)):
        sections.append((np.array([1-damping/2-dc/4,-2*(1-damping/2-dc/4),1-damping/2-dc/4]),
                         np.array([1,-2+damping+dc,1-damping])))
    return sections, gain


def response(parameters, rate, frequency):
    z = np.exp(-2j*np.pi*frequency/rate)
    delta = 1-z
    out = np.ones(len(frequency),complex)*parameters[4]
    for damping,dc in ((parameters[0]/1000,parameters[1]/1e6),(parameters[2]/1000,parameters[3]/1e6)):
        b0=1-damping/2-dc/4
        out *= b0*delta*delta/(delta*delta+damping*z*delta+dc*z)
    return out


def transfer(b,a,z):
    return (b[0]+b[1]*z+b[2]*z*z)/(a[0]+a[1]*z+a[2]*z*z)


@njit(cache=True,nogil=True)
def simulate(x, bs, aa, gain, mode, before):
    y=np.empty_like(x,dtype=np.float64)
    x1=np.zeros((2,2),dtype=np.float32);x2=x1.copy();y1=x1.copy();y2=x1.copy()
    z1=x1.copy();z2=x1.copy()
    for n in range(len(x)):
        for ch in range(2):
            v=np.float32(x[n,ch])
            if before==1:v=np.float32(v*np.float32(gain))
            for s in range(2):
                if before==2 and s==1:v=np.float32(v*np.float32(gain))
                if mode==0:
                    out=np.float32(np.float32(np.float32(np.float32(bs[s,0]*v)+np.float32(bs[s,1]*x1[s,ch]))+np.float32(bs[s,2]*x2[s,ch]))-np.float32(aa[s,1]*y1[s,ch]))
                    out=np.float32(out-np.float32(aa[s,2]*y2[s,ch]))
                    x2[s,ch]=x1[s,ch];x1[s,ch]=v;y2[s,ch]=y1[s,ch];y1[s,ch]=out
                elif mode==1:
                    out=np.float32(bs[s,0]*v+z1[s,ch])
                    z1[s,ch]=np.float32(np.float32(bs[s,1]*v-aa[s,1]*out)+z2[s,ch])
                    z2[s,ch]=np.float32(bs[s,2]*v-aa[s,2]*out)
                elif mode==2:
                    state=np.float32(np.float32(v-aa[s,1]*z1[s,ch])-aa[s,2]*z2[s,ch])
                    out=np.float32(np.float32(bs[s,0]*state+bs[s,1]*z1[s,ch])+bs[s,2]*z2[s,ch])
                    z2[s,ch]=z1[s,ch];z1[s,ch]=state
                elif mode==3:
                    # Numba preserves float32 for Python float(float32).
                    # Use an explicit widening conversion for this candidate.
                    out=np.float32(np.float64(bs[s,0])*np.float64(v)+np.float64(bs[s,1])*np.float64(x1[s,ch])+np.float64(bs[s,2])*np.float64(x2[s,ch])-np.float64(aa[s,1])*np.float64(y1[s,ch])-np.float64(aa[s,2])*np.float64(y2[s,ch]))
                    x2[s,ch]=x1[s,ch];x1[s,ch]=v;y2[s,ch]=y1[s,ch];y1[s,ch]=out
                elif mode==4:
                    difference=np.float32(np.float32(v-np.float32(2.*x1[s,ch]))+x2[s,ch])
                    out=np.float32(np.float32(bs[s,0]*difference-aa[s,1]*y1[s,ch])-aa[s,2]*y2[s,ch])
                    x2[s,ch]=x1[s,ch];x1[s,ch]=v;y2[s,ch]=y1[s,ch];y1[s,ch]=out
                else:
                    state=np.float32(np.float32(v-aa[s,1]*z1[s,ch])-aa[s,2]*z2[s,ch])
                    difference=np.float32(np.float32(state-np.float32(2.*z1[s,ch]))+z2[s,ch])
                    out=np.float32(bs[s,0]*difference)
                    z2[s,ch]=z1[s,ch];z1[s,ch]=state
                v=out
            if before==0:v=np.float32(v*np.float32(gain))
            y[n,ch]=v
    return y


def metrics(predicted,target):
    error=predicted-target
    return {'maximum_absolute_sample_error':float(np.max(abs(error))),
            'rms_error':float(np.sqrt(np.mean(error*error))),
            'relative_rms_error_db':float(20*np.log10(np.linalg.norm(error)/np.linalg.norm(target)))}


def fit(rate):
    folder=ROOT/f'input-{rate}';refs=ROOT/f'reference-{rate}'
    frequencies=FREQUENCIES
    indices=np.rint(frequencies*4).astype(int)
    measured={}
    amplitude_linearity={}
    for color in (0,25,50,75,100):
        values=[]
        for peak in (.02,.2):
            name=f'periodic_multitone_{peak:g}.wav'
            x=wavfile.read(folder/name)[1].astype(float);y=wavfile.read(refs/f'F0_C{color}_G0'/name)[1].astype(float)
            xf=np.fft.rfft(x,axis=0)[indices];yf=np.fft.rfft(y,axis=0)[indices]
            values.append(np.sum(xf.conj()*yf,axis=1)/np.sum(abs(xf)**2,axis=1))
        measured[color]=np.mean(values,axis=0)
        amplitude_linearity[color]=float(np.max(abs(values[0]-values[1])))
    target=measured[0]
    z=np.exp(-2j*np.pi*frequencies/rate)
    w=1/np.maximum(abs(target),.025)
    # Parameters use damping/DC denominator terms rather than nearly cancelling
    # z^-1 coefficients. These map to the same two stable high-pass sections.
    p0=np.array([4.284329067,7.72522694,6.32123356,17.2007531,1.122])
    if rate!=44100:
        p0[:4]*=(44100/rate)**np.array([1,2,1,2])
    def residual(p):
        e=(response(p,rate,frequencies)-target)*w
        return np.r_[e.real,e.imag]
    fits=[]
    for scale in (1,.95,1.05):
        initial=p0.copy();initial[:4]*=scale
        fits.append(least_squares(residual,initial,bounds=([.1,.01,.1,.01,1.10],[30,200,30,400,1.14]),
                                 x_scale='jac',diff_step=1e-4,max_nfev=600,
                                 ftol=1e-14,xtol=1e-14,gtol=1e-14))
    best=min(fits,key=lambda r:r.cost)
    sections,gain=coefficients(best.x)
    report={'sample_rate':rate,'parameters':best.x.tolist(),'cost':float(best.cost),
            'maximum_complex_transfer_error':float(np.max(abs(response(best.x,rate,frequencies)-target))),
            'sections':[{'b':b.tolist(),'a':a.tolist()} for b,a in sections],'gain':float(gain),
            'amplitude_linearity_complex_max':amplitude_linearity[0], 'validation':[]}
    # Independent full-band noise/chirp recordings, never fitted here.
    data=Path('measurements/model-v2-2026-12-14/spectrum')
    for name in ('quiet_fullband_noise.wav','quiet_logchirp.wav','moderate_logchirp.wav'):
        x=wavfile.read(data/f'input-{rate}'/name)[1].astype(float)
        target_audio=wavfile.read(data/f'reference-{rate}/F0_C0_G0'/name)[1].astype(float)
        f=np.fft.rfftfreq(len(x),1/rate);h=response(best.x,rate,f[1:])
        full=np.r_[0j,h]
        predicted=np.fft.irfft(np.fft.rfft(x,axis=0)*full[:,None],n=len(x),axis=0)
        report['validation'].append({'probe':name,'implementation':'double_LTI_periodic',**metrics(predicted,target_audio)})
    # Joint Color ratio removes the fitted HP path and isolates 3 peak parameters.
    colors=[]
    for color in (25,50,75,100):
        color_target=measured[color]/measured[0]
        def peak_response(p):
            fc,q,db=p;omega=2*np.pi*fc/rate;A=10**(db/40);alpha=np.sin(omega)/(2*q);c=np.cos(omega);a0=1+alpha/A
            return transfer(np.array([1+alpha*A,-2*c,1-alpha*A])/a0,
                            np.array([1,-2*c/a0,(1-alpha/A)/a0]),z)
        def res(p):
            e=peak_response(p)-color_target;return np.r_[e.real,e.imag]
        initial=[40+6679*(color/100)**3.2194,.70,8*color/100]
        result=least_squares(res,initial,bounds=([10,.1,0],[rate*.49,5,12]),
                             x_scale=[1000,1,1],diff_step=1e-5,max_nfev=500,
                             ftol=1e-13,xtol=1e-13,gtol=1e-13)
        colors.append({'color':color,'frequency_hz':float(result.x[0]),'q':float(result.x[1]),
                       'gain_db':float(result.x[2]),'maximum_complex_error':float(np.max(abs(peak_response(result.x)-color_target)))})
    report['color']=colors
    path=ROOT/f'fit-{rate}.json';path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)


def quantize(rate):
    frequencies=FREQUENCIES
    ids=np.rint(frequencies*4).astype(int)
    responses=[]
    for peak in (.02,.2):
        name=f'periodic_multitone_{peak:g}.wav'
        x=wavfile.read(ROOT/f'input-{rate}'/name)[1].astype(float)
        y=wavfile.read(ROOT/f'reference-{rate}/F0_C0_G0'/name)[1].astype(float)
        xf=np.fft.rfft(x,axis=0)[ids];yf=np.fft.rfft(y,axis=0)[ids]
        responses.append(np.sum(xf.conj()*yf,axis=1)/np.sum(abs(xf)**2,axis=1))
    target=np.mean(responses,axis=0)
    weight=1/np.maximum(abs(target),.025)
    initial=json.loads((ROOT/f'fit-{rate}.json').read_text())['parameters']
    unit=2.**-24
    product=initial[1]*initial[3]/(unit*1e6)**2
    candidates=[]
    for dc1 in range(100,171):
        center=int(round(product/dc1))
        for dc2 in range(center-3,center+4):
            def full(p):return np.array([p[0],dc1*unit*1e6,p[1],dc2*unit*1e6,p[2]])
            def residual(p):
                e=(response(full(p),rate,frequencies)-target)*weight
                return np.r_[e.real,e.imag]
            result=least_squares(residual,[initial[0],initial[2],initial[4]],
                bounds=([1,2,1.10],[10,16,1.14]),x_scale=[4,6,1],diff_step=1e-5,
                max_nfev=35,ftol=1e-10,xtol=1e-10,gtol=1e-10)
            # Float a1 has twice a2's ULP here. Enforce that parity explicitly.
            ks=[]
            for damping,n in ((result.x[0],dc1),(result.x[1],dc2)):
                k=int(round(damping/(unit*1000)))
                if (k+n)%2:k+=1
                ks.append(k)
            best=None
            for delta1,delta2 in itertools.product((-2,0,2),repeat=2):
                p=full([float((ks[0]+delta1)*unit*1000),float((ks[1]+delta2)*unit*1000),1.])
                h=response(p,rate,frequencies)
                scale=float(np.real(np.vdot(h*weight,target*weight))/np.sum(abs(h*weight)**2))
                p[4]=scale;e=(h*scale-target)*weight;cost=float(np.mean(abs(e)**2))
                if best is None or cost<best['cost']:best={'cost':cost,'parameters':p.tolist(),'dc_units':[dc1,dc2],'damping_units':[ks[0]+delta1,ks[1]+delta2]}
            candidates.append(best)
    candidates.sort(key=lambda row:row['cost'])
    (ROOT/f'quantized-frequency-{rate}.json').write_text(json.dumps(candidates[:30],indent=2)+'\n')
    # Validate float-state candidates on independent source/proprietary renders.
    data=Path('measurements/model-v2-2026-12-14/spectrum')
    x=wavfile.read(data/f'input-{rate}/moderate_logchirp.wav')[1].astype(float)
    target_audio=wavfile.read(data/f'reference-{rate}/F0_C0_G0/moderate_logchirp.wav')[1].astype(float)
    # Match its one complete warm-up cycle; filters start at zero here, but the
    # first cycle's response settles long before the recorded second cycle.
    extended=np.concatenate((x,x))
    validations=[]
    for candidate in candidates[:80]:
        sections,gain=coefficients(candidate['parameters'])
        bs=np.array([b for b,a in sections],np.float32)
        aa=np.array([a for b,a in sections],np.float32)
        for mode,reverse,before in itertools.product(range(6),(False,True),range(3)):
            pred=simulate(extended,bs[::-1].copy() if reverse else bs,aa[::-1].copy() if reverse else aa,gain,mode,before)[len(x):]
            validations.append({'frequency_cost':candidate['cost'],'parameters':candidate['parameters'],
                'b':bs.tolist(),'a':aa.tolist(),'mode':('DF1','DF2T','DF2','DF1_double_accum','DF1_diff','DF2_diff')[mode],
                'section_reversed':reverse,'gain_position':before,**metrics(pred,target_audio)})
    validations.sort(key=lambda row:row['rms_error'])
    (ROOT/f'quantized-validation-{rate}.json').write_text(json.dumps(validations,indent=2)+'\n')
    print(json.dumps(validations[:5],indent=2),flush=True)


def color_controls(rate):
    folder=ROOT/f'color-input-{rate}';folder.mkdir(parents=True,exist_ok=True)
    import shutil
    name='periodic_multitone_0.2.wav'
    shutil.copyfile(ROOT/f'input-{rate}'/name,folder/name)
    controls=sorted(set([0.,25.,31.25,37.5,43.75,50.,56.25,62.5,68.75,75.,81.25,87.5,93.75,100.,30.,40.,60.,70.,80.,90.]))
    plan=ROOT/f'color-plan-{rate}.json'
    plan.write_text(json.dumps({'cases':[{'name':f'F0_C{c:g}_G0','parameters':{'0':0,'1':c/100,'2':.5}}
                                        for c in controls]},indent=2)+'\n')
    output=ROOT/f'color-reference-{rate}'
    subprocess.run([str(Path('build-mac/FatstackRender_artefacts/Release/FatstackRender').resolve()),
        '--plugin','/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3','--input',str(folder.resolve()),
        '--output',str(output.resolve()),'--plan',str(plan.resolve()),'--sample-rate',str(rate),
        '--warmup-cycles','2'],check=True)
    frequencies=FREQUENCIES;ids=np.rint(frequencies*4).astype(int);z=np.exp(-2j*np.pi*frequencies/rate)
    x=wavfile.read(folder/name)[1].astype(float);xf=np.fft.rfft(x,axis=0)[ids]
    base=wavfile.read(output/'F0_C0_G0'/name)[1].astype(float)
    basef=np.fft.rfft(base,axis=0)[ids]
    rows=[]
    for color in controls[1:]:
        target=wavfile.read(output/f'F0_C{color:g}_G0'/name)[1].astype(float)
        yf=np.fft.rfft(target,axis=0)[ids]
        response_ratio=np.sum(basef.conj()*yf,axis=1)/np.sum(abs(basef)**2,axis=1)
        def peak(p,f):
            fc,q,db=p;omega=2*np.pi*fc/rate;A=10**(db/40);alpha=np.sin(omega)/(2*q);c=np.cos(omega);a0=1+alpha/A
            return transfer(np.array([1+alpha*A,-2*c,1-alpha*A])/a0,
                            np.array([1,-2*c/a0,(1-alpha/A)/a0]),np.exp(-2j*np.pi*f/rate))
        def residual(p):
            e=peak(p,frequencies)-response_ratio
            return np.r_[e.real,e.imag]
        initial=[40+6679*(color/100)**3.2194,.7,8*color/100]
        result=least_squares(residual,initial,bounds=([10,.1,0],[rate*.49,5,12]),
            x_scale=[1000,1,1],diff_step=1e-5,max_nfev=300,ftol=1e-13,xtol=1e-13,gtol=1e-13)
        row={'color':color,'frequency_hz':float(result.x[0]),'q':float(result.x[1]),'gain_db':float(result.x[2]),
             'max_complex_error':float(np.max(abs(peak(result.x,frequencies)-response_ratio))),
             'rms_complex_error':float(np.sqrt(np.mean(abs(peak(result.x,frequencies)-response_ratio)**2))),
             'b0':None}
        row['validation']=[]
        # Validate isolated Color using reference F0/C0 output as independently
        # measured linear input, against other probe types not fitted here.
        data=Path('measurements/model-v2-2026-12-14/spectrum')
        if color in (50,100):
            for probe in ('quiet_fullband_noise.wav','quiet_logchirp.wav','moderate_logchirp.wav'):
                source=wavfile.read(data/f'reference-{rate}/F0_C0_G0'/probe)[1].astype(float)
                expected=wavfile.read(data/f'reference-{rate}/F0_C{color:g}_G0'/probe)[1].astype(float)
                f=np.fft.rfftfreq(len(source),1/rate)
                predicted=np.fft.irfft(np.fft.rfft(source,axis=0)*peak(result.x,f)[:,None],n=len(source),axis=0)
                c=color/100;fc=40.0781314+6679.16488*c**3.21940381;w=2*np.pi*fc/rate
                q=1/(2*np.sinh(np.log(2)/2*1.893*w/np.sin(w)))
                old=np.fft.irfft(np.fft.rfft(source,axis=0)*peak([fc,q,8*c],f)[:,None],n=len(source),axis=0)
                row['validation'].append({'probe':probe,'baseline':metrics(old,expected),'fitted':metrics(predicted,expected)})
        rows.append(row)
    (ROOT/f'color-controls-{rate}.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)


def color_law_validate(rate):
    """Validate a public fastapprox frequency law on independent Color audio.

    The input to these comparisons is reference F0/C0 audio, so this isolates
    the Color biquad and does not assert input-to-output plugin equivalence.
    The frequency constants are not fitted to the validation recordings.
    """
    helper=Path('measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/libfastapprox_strict.dylib')
    lib=ctypes.CDLL(str(helper.resolve()))
    for name,count in [('fa_pow',2),('fa_db_exp2',1),('fa_db_pow',1),('fa_db_exp',1),('fa_db_split',1)]:
        function=getattr(lib,name)
        function.argtypes=[ctypes.c_float]*count
        function.restype=ctypes.c_float
    def frequency(color):
        # Preserve the public approximation's float32 call and operation order.
        return float(np.float32(np.float32(40)+np.float32(6680)*np.float32(lib.fa_pow(color,3.219))))
    if (ROOT/f'color-controls-{rate}.json').exists():
        rows=[]
        for measured in json.loads((ROOT/f'color-controls-{rate}.json').read_text()):
            color=measured['color']/100
            row={'color':measured['color'],'frequency_measured':measured['frequency_hz'],
                 'fastpow_frequency':frequency(color),
                 'old_frequency':40.0781314+6679.16488*color**3.21940381,
                 'measured_gain_db':measured['gain_db']}
            for name in ['fa_db_exp2','fa_db_pow','fa_db_exp','fa_db_split']:
                row[name+'_gain']=float(40*np.log10(getattr(lib,name)(4*color)))
            rows.append(row)
        (ROOT/f'fastapprox-color-map-{rate}.json').write_text(json.dumps(rows,indent=2)+'\n')
    models=['baseline','frequency','frequency_gain_exp2','frequency_gain_pow',
            'frequency_gain_exp','frequency_gain_split','frequency_gain_exp2sqrt','frequency_gain_powsqrt']
    def peak(color,frequencies,model):
        fc=40.0781314+6679.16488*color**3.21940381 if model=='baseline' else frequency(color)
        omega=2*np.pi*fc/rate
        sine=np.sin(omega);cosine=np.cos(omega)
        alpha=sine*np.sinh(np.log(2)/2*1.893*omega/sine)
        if model in ['baseline','frequency']:
            amplitude=10**(8*color/40)
        elif model.endswith('sqrt'):
            amplitude=float(np.float32(np.sqrt(np.float32(getattr(lib,'fa_db_'+model.split('_')[-1][:-4])(8*color)))))
        else:
            amplitude=getattr(lib,'fa_db_'+model.split('_')[-1])(4*color)
        a0=1+alpha/amplitude
        b=np.array([1+alpha*amplitude,-2*cosine,1-alpha*amplitude])/a0
        a=np.array([1,-2*cosine/a0,(1-alpha/amplitude)/a0])
        return transfer(b,a,np.exp(-2j*np.pi*frequencies/rate))
    data=Path('measurements/model-v2-2026-12-14/spectrum')
    validation=[]
    for color in (50,100):
        for probe in ('quiet_fullband_noise.wav','quiet_logchirp.wav','moderate_logchirp.wav'):
            source=wavfile.read(data/f'reference-{rate}/F0_C0_G0'/probe)[1].astype(float)
            target=wavfile.read(data/f'reference-{rate}/F0_C{color}_G0'/probe)[1].astype(float)
            frequencies=np.fft.rfftfreq(len(source),1/rate)
            transformed=np.fft.rfft(source,axis=0)
            for model in models:
                predicted=np.fft.irfft(transformed*peak(color/100,frequencies,model)[:,None],n=len(source),axis=0)
                validation.append({'color':color,'probe':probe,'model':model,**metrics(predicted,target),
                                   'middle_500_trimmed':metrics(predicted[500:-500],target[500:-500])})
    (ROOT/f'fastapprox-color-validation-{rate}.json').write_text(json.dumps(validation,indent=2)+'\n')
    print(json.dumps([row for row in validation if row['model'] in ('baseline','frequency')],indent=2),flush=True)


def color_rational():
    """Identify one Color biquad from noise; validate on separate chirps."""
    helper=Path('measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/libfastapprox_strict.dylib')
    lib=ctypes.CDLL(str(helper.resolve()))
    lib.fa_pow.argtypes=[ctypes.c_float]*2;lib.fa_pow.restype=ctypes.c_float
    data=Path('measurements/model-v2-2026-12-14/spectrum')
    rows=[]
    for rate in (44100,48000,96000):
        for color in (50,100):
            folder=data/f'reference-{rate}'
            source=wavfile.read(folder/'F0_C0_G0/quiet_fullband_noise.wav')[1].astype(float)
            target=wavfile.read(folder/f'F0_C{color}_G0/quiet_fullband_noise.wav')[1].astype(float)
            matrix=np.c_[source[2:].ravel(),source[1:-1].ravel(),source[:-2].ravel(),
                         -target[1:-1].ravel(),-target[:-2].ravel()]
            fitted=np.linalg.lstsq(matrix,target[2:].ravel(),rcond=None)[0]
            c=color/100
            fc=float(np.float32(np.float32(40)+np.float32(6680)*np.float32(lib.fa_pow(c,3.219))))
            omega=2*np.pi*fc/rate;amplitude=10**(8*c/40)
            alpha=np.sin(omega)*np.sinh(np.log(2)/2*1.893*omega/np.sin(omega))
            a0=1+alpha/amplitude
            ideal=np.array([1+alpha*amplitude,-2*np.cos(omega),1-alpha*amplitude,
                            -2*np.cos(omega),1-alpha/amplitude])/a0
            units=np.abs(np.spacing(ideal.astype(np.float32))).astype(float)
            row={'sr':rate,'color':color,'frequency':fc,'measured':fitted.tolist(),
                 'ideal':ideal.tolist(),'delta_units':((fitted-ideal)/units).tolist(),
                 'rms_prediction_error':float(np.sqrt(np.mean((matrix@fitted-target[2:].ravel())**2))),
                 'validation':[]}
            for probe in ('quiet_logchirp.wav','moderate_logchirp.wav'):
                x=wavfile.read(folder/'F0_C0_G0'/probe)[1].astype(float)
                y=wavfile.read(folder/f'F0_C{color}_G0'/probe)[1].astype(float)
                frequencies=np.fft.rfftfreq(len(x),1/rate)
                z=np.exp(-2j*np.pi*frequencies/rate)
                for quantized in (False,True):
                    p=fitted.astype(np.float32).astype(float) if quantized else fitted
                    h=transfer(p[:3],np.r_[1,p[3:]],z)
                    prediction=np.fft.irfft(np.fft.rfft(x,axis=0)*h[:,None],n=len(x),axis=0)
                    row['validation'].append({'probe':probe,'float32_coefficients':quantized,
                        **metrics(prediction,y),'middle_500_trimmed':metrics(prediction[500:-500],y[500:-500])})
            rows.append(row)
    (ROOT/'color-rational-noise-coefficients.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)


def load_color_control_helper():
    helper=ROOT/'control_float_helpers'
    source=helper/'helper.c';library=helper/'helper.dylib'
    includes=Path('../fastapprox/fastapprox/src')
    command=['clang','-shared','-fPIC','-O3','-ffp-contract=off','-I',str(includes.resolve()),
             str(source.resolve()),'-o',str(library.resolve())]
    subprocess.run(command,check=True)
    (helper/'build.json').write_text(json.dumps({'command':command,
        'public_fastapprox_revision':'259f553d6f8463e4cb4ad5d0275bf2960ae98e41',
        'samples_per_candidate':131072,'coefficient_update_interval':32},indent=2)+'\n')
    lib=ctypes.CDLL(str(library.resolve()))
    lib.fl_control.argtypes=[ctypes.c_float]*4+[ctypes.c_int]*5+[ctypes.POINTER(ctypes.c_float)]
    lib.fl_control.restype=None
    return lib


def color_float_controls():
    """Bounded test of plausible float parameter/coefficient interpolation."""
    lib=load_color_control_helper()
    fa=ctypes.CDLL(str(Path('measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/libfastapprox_strict.dylib').resolve()))
    fa.fa_pow.argtypes=[ctypes.c_float]*2;fa.fa_pow.restype=ctypes.c_float
    measured=json.loads((ROOT/'color-rational-noise-coefficients.json').read_text())
    candidates=[]
    for settings in itertools.product((0,1),(0,1),(0,1,2,3),(0,1,2),(0,1,2,3),(1.893,1.893008,1.9)):
        precision,calculation,amplitude,interpolation,alpha_mode,bandwidth=settings
        rows=[];cost=0
        for measured_row in measured:
            rate=measured_row['sr'];color=measured_row['color']
            fc=np.float32(np.float32(40)+np.float32(6680)*np.float32(fa.fa_pow(color/100,3.219)))
            result=np.empty(7,np.float32)
            lib.fl_control(rate,fc,8*color/100,bandwidth,precision,calculation,amplitude,
                           interpolation,alpha_mode,result.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
            target=np.array(measured_row['measured'])
            units=np.maximum(np.abs(np.spacing(target.astype(np.float32))).astype(float),2**-24)
            error=(result[:5]-target)/units
            cost+=float(np.mean(error*error))
            rows.append({'sr':rate,'color':color,'output':result.tolist(),'error_units':error.tolist()})
        candidates.append({'precision':precision,'calc':calculation,'amplitude':amplitude,
            'interpolation':interpolation,'alpha_mode':alpha_mode,'bandwidth':bandwidth,'cost':cost,'rows':rows})
    candidates.sort(key=lambda row:row['cost'])
    (ROOT/'color-control-float-candidates.json').write_text(json.dumps(candidates[:20],indent=2)+'\n')
    print(json.dumps(candidates[:1],indent=2),flush=True)


def color_smoother_validate():
    """Test the identified float FMA/snap parameter smoother in isolation."""
    lib=load_color_control_helper()
    fa=ctypes.CDLL(str(Path('measurements/sample-accuracy-2026-12-14/dynamics/fastapprox_helpers/libfastapprox_strict.dylib').resolve()))
    fa.fa_pow.argtypes=[ctypes.c_float]*2;fa.fa_pow.restype=ctypes.c_float
    data=Path('measurements/model-v2-2026-12-14/spectrum')
    report={'decay':{'44100':.99773406982421875,'48000':.997920989990234375,
                     '96000':.99896240234375},'recurrence':'next=fmaf(decay,state-target,target); if(next==state) next=target',
            'parameter_initials':{'frequency':40,'gain_db':0},'cases':[]}
    for rate,color in itertools.product((44100,48000,96000),(50,100)):
        fc=float(np.float32(np.float32(40)+np.float32(6680)*np.float32(fa.fa_pow(color/100,3.219))))
        cases=[]
        for calc,interp in itertools.product((0,1),(0,1,2)):
            result=np.empty(7,np.float32)
            lib.fl_control(rate,fc,8*color/100,1.893,2,calc,0,interp,0,
                           result.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
            cases.append({'coefficient_math':('double_to_float','float')[calc],
                'coefficient_update':('float_linear_32','float_alpha_1_over_32','immediate')[interp],
                'coefficients':result[:5].astype(float).tolist(),'frequency_state':float(result[5]),
                'gain_state_db':float(result[6]),'validation':[]})
        # This is the root implementation's existing double coefficient formula,
        # with only the parameter recurrence changed to the measured float one.
        omega=2*np.pi*fc/rate;amplitude=10**((8*color/100)/40)
        alpha=np.sin(omega)*np.sinh(np.log(2)/2*1.893*omega/np.sin(omega));a0=1+alpha/amplitude
        p=np.array([1+alpha*amplitude,-2*np.cos(omega),1-alpha*amplitude,
                    -2*np.cos(omega),1-alpha/amplitude])/a0
        cases.insert(0,{'coefficient_math':'double','coefficient_update':'existing_double_linear_32',
            'coefficients':p.tolist(),'frequency_state':fc,'gain_state_db':8*color/100,'validation':[]})
        for probe in ('quiet_fullband_noise.wav','quiet_logchirp.wav','moderate_logchirp.wav'):
            source=wavfile.read(data/f'reference-{rate}/F0_C0_G0'/probe)[1].astype(float)
            target=wavfile.read(data/f'reference-{rate}/F0_C{color}_G0'/probe)[1].astype(float)
            frequencies=np.fft.rfftfreq(len(source),1/rate);z=np.exp(-2j*np.pi*frequencies/rate)
            transformed=np.fft.rfft(source,axis=0)
            for case in cases:
                coeffs=np.array(case['coefficients']);h=transfer(coeffs[:3],np.r_[1.,coeffs[3:]],z)
                predicted=np.fft.irfft(transformed*h[:,None],n=len(source),axis=0)
                case['validation'].append({'probe':probe,**metrics(predicted,target),
                    'middle_500_trimmed':metrics(predicted[500:-500],target[500:-500])})
        report['cases'].append({'sample_rate':rate,'color':color,'frequency_target':fc,
                                'gain_target_db':8*color/100,'candidates':cases})
    (ROOT/'color-fma-snap-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    for row in report['cases']:
        print(json.dumps({'rate':row['sample_rate'],'color':row['color'],'candidates':[
            {'math':case['coefficient_math'],'update':case['coefficient_update'],
             'frequency_state':case['frequency_state'],'gain_state_db':case['gain_state_db'],
             'moderate_chirp':case['validation'][-1]} for case in row['candidates']]}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sample-rate',type=int,default=44100)
    p.add_argument('--render',action='store_true');p.add_argument('--fit',action='store_true')
    p.add_argument('--quantize',action='store_true')
    p.add_argument('--color-controls',action='store_true');p.add_argument('--color-law',action='store_true')
    p.add_argument('--color-rational',action='store_true');p.add_argument('--color-float-controls',action='store_true')
    p.add_argument('--color-fma-snap',action='store_true');a=p.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    if a.render:render(a.sample_rate)
    if a.fit:fit(a.sample_rate)
    if a.quantize:quantize(a.sample_rate)
    if a.color_controls:color_controls(a.sample_rate)
    if a.color_law:color_law_validate(a.sample_rate)
    if a.color_rational:color_rational()
    if a.color_float_controls:color_float_controls()
    if a.color_fma_snap:color_smoother_validate()


if __name__=='__main__':main()
