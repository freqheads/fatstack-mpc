#!/usr/bin/env python3
"""Bounded black-box tests of Color coefficient endpoint history and math."""
import argparse
import ctypes
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from scipy.signal import lfilter


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/sample-accuracy-2026-12-15/linear-v3'
OLD=ROOT/'measurements/sample-accuracy-2026-12-14'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(44100,96000)
PROBES=('quiet_noise.wav','noise.wav','stereo_tones.wav')
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
using Coeff=std::array<double,5>;
float smooth(float state,float target,float decay){float n=std::fma(decay,state-target,target);return n==state?target:n;}
float frequency(float c){return c<=0.f?40.f:40.f+6680.f*fatstackMath::pow(c,3.219f);}
Coeff coefficient(double rate,double fc,double db,double bw,int calc,int amp,int reciprocal,int activation){
 if(activation && db==0.)return {1,0,0,0,0};
 double w=6.283185307179586476925286766559*fc/rate,s=std::sin(w),c=std::cos(w),A=std::pow(10.,db/40.);
 if(amp==1)A=fatstackMath::pow(10.f,float(db)*.025f);
 if(amp==2)A=std::sqrt(fatstackMath::decibels(float(db)));
 if(amp==3)A=fatstackMath::exp2(float(db)*.08304820237218406f);
 double alpha=s*std::sinh(std::log(2.)/2.*bw*w/s);
 double a0=1.+alpha/A;
 Coeff raw={1.+alpha*A,-2.*c,1.-alpha*A,-2.*c,1.-alpha/A};
 if(calc){
  float wf=float(w),sf=std::sin(wf),cf=std::cos(wf),af=float(A);
  float al=sf*std::sinh(float(std::log(2.))*.5f*float(bw)*wf/sf);
  float divisor=1.f+al/af;
  std::array<float,5> r={1.f+al*af,-2.f*cf,1.f-al*af,-2.f*cf,1.f-al/af};
  float scale=1.f/divisor;
  if(reciprocal==2)scale=fatstackMath::pow(divisor,-1.f);
  if(reciprocal==3)scale=1.f/fatstackMath::pow(divisor,1.f);
  for(size_t k=0;k<5;k++)raw[k]=reciprocal==0?r[k]/divisor:r[k]*scale;
  return raw;
 }
 double scale=1./a0;
 if(reciprocal==2)scale=fatstackMath::pow(float(a0),-1.f);
 if(reciprocal==3)scale=1.f/fatstackMath::pow(float(a0),1.f);
 for(double&v:raw)v=reciprocal==0?v/a0:v*scale;
 return raw;
}
extern "C" void simulate(size_t n,const double*input,double*output,double rate,float initial,size_t event,
 int calc,int amp,int reciprocal,double bw,int mode,int activation,double*final){
 float decay=rate==44100?.99773406982421875f:.99896240234375f,fs=40,gs=0;
 Coeff start={1,0,0,0,0},end=start,current=start;std::array<float,5> state={1,0,0,0,0},target=state,delta={0};
 double memory[2][4]={{0}};float previous=initial;
 for(size_t i=0;i<n;i++){
  float value=i<event?initial:.04f;
  fs=smooth(fs,frequency(value),decay);gs=smooth(gs,8.f*value,decay);
  const size_t phase=i&31u;
  if(phase==0){
   start=end;end=coefficient(rate,fs,gs,bw,calc,amp,reciprocal,activation);
   for(size_t k=0;k<5;k++){target[k]=float(end[k]);delta[k]=(target[k]-state[k])*(1.f/32.f);}
  }
  if(i==0 || (activation==2 && previous==0.f && value!=0.f)){
   start=end=coefficient(rate,fs,gs,bw,calc,amp,reciprocal,activation);
   for(size_t k=0;k<5;k++){target[k]=state[k]=float(end[k]);delta[k]=0;}
  }
  for(size_t k=0;k<5;k++)current[k]=mode==0?start[k]+double(phase)/32.*(end[k]-start[k]):double(state[k]);
  if(input && output)for(size_t ch=0;ch<2;ch++){
   auto&s=memory[ch];const double x=input[2*i+ch];double y=current[0]*x+current[1]*s[0]+current[2]*s[1]-current[3]*s[2]-current[4]*s[3];
   s[1]=s[0];s[0]=x;s[3]=s[2];s[2]=y;output[2*i+ch]=y;
  }
  for(size_t k=0;k<5;k++){
   if(mode==1)state[k]+=delta[k];
   if(mode==2)state[k]+=(target[k]-state[k])*(1.f/32.f);
   if(mode==3 || mode==4){float v=std::fma(31.f/32.f,state[k]-target[k],target[k]);state[k]=(mode==4 && v==state[k])?target[k]:v;}
  }
  previous=value;
 }
 for(size_t k=0;k<5;k++)final[k]=current[k];final[5]=fs;final[6]=gs;
}
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def event_frame(rate):
    return int(round(rate*.75/64))*64


def history_plan(rate):
    rows=[]
    for name,initial,final in [('static_low',.04,.04),('repeat_low',.04,.04),
                              ('up_from_zero',0.,.04),('down_from_high',.86,.04),('baseline',0.,0.)]:
        rows.append({'name':name,'parameters':{'0':0.,'1':initial,'2':.5},
                     'events':[{'frame':event_frame(rate),'parameters':{'1':final}}]})
    return {'cases':rows}


def render_history():
    OUT.mkdir(parents=True,exist_ok=True)
    for rate in RATES:
        destination=OUT/f'history-reference-{rate}'
        if destination.exists():raise FileExistsError(destination)
        plan=OUT/f'history-plan-{rate}.json'
        plan.write_text(json.dumps(history_plan(rate),indent=2)+'\n')
        subprocess.run([str(HOST),'--plugin',str(REFERENCE),
            '--input',str(OLD/f'automation/suite/input-{rate}'),'--output',str(destination),
            '--plan',str(plan),'--sample-rate',str(rate),'--block-size','128'],check=True)


def metrics(predicted,target):
    error=predicted-target
    return {'maximum_absolute_sample_error':float(np.max(abs(error))),
            'rms_error':float(np.sqrt(np.mean(error*error))),
            'relative_rms_error_db':float(20*np.log10(max(np.linalg.norm(error),1e-30)/max(np.linalg.norm(target),1e-30)))}


def analyze_history():
    OUT.mkdir(parents=True,exist_ok=True)
    report={'scope':'Existing automation-suite input at44.1/96kHz. F0/G0. FinalColor.04 '
        'through three control histories, with identical event boundaries and deterministic repeat. '
        'No fitting, normalization, time alignment, or holdout input.', 'cases':[]}
    for rate in RATES:
        folder=OUT/f'history-reference-{rate}'
        p=OUT/f'history-plan-{rate}.json'
        if json.loads(p.read_text())!=history_plan(rate):raise ValueError('Plan drift')
        event=event_frame(rate)
        for probe in PROBES:
            arrays={}
            for name in ('static_low','repeat_low','up_from_zero','down_from_high','baseline'):
                sr,a=wavfile.read(folder/name/probe)
                if sr!=rate or a.ndim!=2 or a.shape[1]!=2 or not np.isfinite(a).all():raise ValueError(probe)
                arrays[name]=a.astype(float)
            source=OLD/f'automation/suite/input-{rate}'/probe
            for name in ('repeat_low','up_from_zero','down_from_high'):
                for window,begin in [('event_plus_500ms',event+rate//2),('last_second',len(arrays[name])-rate)]:
                    a=arrays[name][begin:];b=arrays['static_low'][begin:]
                    report['cases'].append({'sample_rate':rate,'probe':probe,'history':name,
                        'event_frame':event,'window':window,'begin_frame':begin,'frames':len(a),
                        'bitwise_equal':bool(np.array_equal(a,b)),**metrics(a,b),
                        'reference_sha256':sha(folder/name/probe),'static_sha256':sha(folder/'static_low'/probe),
                        'input_sha256':sha(source),'plan_sha256':sha(p)})
    (OUT/'history-results.json').write_text(json.dumps(report,indent=2)+'\n')
    for row in report['cases']:
        if row['window']=='last_second':print(json.dumps(row),flush=True)


def nominal_coefficients(rate,color=.04):
    helper=OLD/'dynamics/fastapprox_helpers/libportable.dylib'
    lib=ctypes.CDLL(str(helper));lib.portable_pow.argtypes=[ctypes.c_float]*2;lib.portable_pow.restype=ctypes.c_float
    frequency=float(np.float32(np.float32(40)+np.float32(6680)*np.float32(lib.portable_pow(color,3.219))))
    omega=2*np.pi*frequency/rate;amplitude=10**((8*color)/40)
    alpha=np.sin(omega)*np.sinh(np.log(2)/2*1.893*omega/np.sin(omega));scale=1/(1+alpha/amplitude)
    return np.array([(1+alpha*amplitude)*scale,-2*np.cos(omega)*scale,(1-alpha*amplitude)*scale,
                     -2*np.cos(omega)*scale,(1-alpha/amplitude)*scale])


def conditioned_coefficients(p):
    damping,dc,boost,residue=p/np.array([1000,1e6,1000,1e6])
    a1=-2+damping+dc;a2=1-damping
    return np.array([1+boost,a1,a2-boost+residue,a1,a2])


def fit_history_coefficients():
    """Fit noise only, then validate the endpoint transfer on other probes.

    Quiet noise is an amplitude-scaled version of the training noise, so the
    stereo tones are the distinct waveform excluded from this particular fit.
    This is a diagnostic of history-dependent effective coefficients, not a
    proposed general coefficient law.
    """
    rows=[]
    for rate in RATES:
        folder=OUT/f'history-reference-{rate}'
        nominal=nominal_coefficients(rate)
        initial=np.array([(1-nominal[4])*1000,(1+nominal[3]+nominal[4])*1e6,
                          (nominal[0]-1)*1000,0.])
        for history in ('static_low','up_from_zero','down_from_high'):
            # A .5-second prefix settles a fresh fixed filter before scoring the
            # final second. Both reference recordings are already long settled.
            source=wavfile.read(folder/'baseline/noise.wav')[1][-3*rate//2:].astype(float)
            target=wavfile.read(folder/history/'noise.wav')[1][-rate:].astype(float)
            def prediction(p):
                c=conditioned_coefficients(p)
                return lfilter(c[:3],np.r_[1,c[3:]],source,axis=0)[-rate:]
            def residual(p):return (prediction(p)-target).ravel()
            def jacobian(p):
                c=conditioned_coefficients(p);a=np.r_[1,c[3:]]
                y=lfilter(c[:3],a,source,axis=0)
                x1=np.vstack((np.zeros((1,2)),source[:-1]));x2=np.vstack((np.zeros((2,2)),source[:-2]))
                y1=np.vstack((np.zeros((1,2)),y[:-1]));y2=np.vstack((np.zeros((2,2)),y[:-2]))
                forcing=[(x1-x2-y1+y2)/1000,(x1-y1)/1e6,(source-x2)/1000,x2/1e6]
                return np.column_stack([lfilter([1],a,f,axis=0)[-rate:].ravel() for f in forcing])
            result=least_squares(residual,initial,jac=jacobian,x_scale='jac',max_nfev=120,
                bounds=([.5,.1,-10,-10],[30,500,10,10]),ftol=1e-12,xtol=1e-12,gtol=1e-12)
            fitted=conditioned_coefficients(result.x)
            row={'sample_rate':rate,'history':history,'parameters':result.x.tolist(),
                'parameter_units':['damping_x1000','DC_denominator_x1e6','b0_minus1_x1000','DC_numerator_residue_x1e6'],
                'coefficients':fitted.tolist(),'nominal_coefficients':nominal.tolist(),
                'delta_float_units':((fitted-nominal)/np.abs(np.spacing(nominal.astype(np.float32)))).tolist(),
                'optimizer_evaluations':result.nfev,'training_noise':metrics(prediction(result.x),target),'validation':[]}
            for probe in ('quiet_noise.wav','stereo_tones.wav'):
                x=wavfile.read(folder/'baseline'/probe)[1][-3*rate//2:].astype(float)
                y=wavfile.read(folder/history/probe)[1][-rate:].astype(float)
                for label,c in [('nominal',nominal),('noise_fitted',fitted)]:
                    predicted=lfilter(c[:3],np.r_[1,c[3:]],x,axis=0)[-rate:]
                    row['validation'].append({'probe':probe,'model':label,**metrics(predicted,y)})
            rows.append(row)
    (OUT/'history-coefficients.json').write_text(json.dumps({'scope':'Noise-trained effective final Color04 '
        'coefficient fits, with b1=a1. No general control law claimed. Quiet noise shares training waveform; '
        'stereo tones were excluded from this fit. All scoring uses raw final1s with no normalization/alignment.',
        'rows':rows},indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)


def search_coefficient_updates(activation_search=False):
    """Prune a declared grid with C100 anchors; rank noise, validate tones."""
    OUT.mkdir(parents=True,exist_ok=True)
    header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
    anchors=[r for r in json.loads((OLD/'linear/color-rational-noise-coefficients.json').read_text())
             if r['color']==100 and r['sr'] in RATES]
    configurations=[{'calc':calc,'amplitude':amp,'reciprocal':reciprocal,'bandwidth':bw,'interpolation':mode}
                    for calc,amp,reciprocal,bw,mode in itertools.product(range(2),range(4),range(4),(1.893,1.9),range(5))]
    # 2*4*4*2*5 = 320 candidates, declared before evaluation.
    with tempfile.TemporaryDirectory(prefix='fatstack-linear-v3-') as temp:
        temp=Path(temp);cpp=temp/'helper.cpp';cpp.write_text(CPP);library=temp/'helper.dylib'
        subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(header.parent),str(cpp),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).simulate;api.restype=None
        vector=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_double,ctypes.c_float,
                      ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_int,vector]
        def call(config,rate,initial,source=None,event=None):
            count=3*rate+17 if source is None else len(source)
            final=np.empty(7);output=None if source is None else np.empty_like(source)
            api(count,None if source is None else source.ctypes.data,
                None if output is None else output.ctypes.data,rate,initial,
                count+1 if event is None else event,config['calc'],config['amplitude'],
                config['reciprocal'],config['bandwidth'],config['interpolation'],config.get('activation',0),final)
            return output,final
        ranked=[]
        for config in configurations:
            anchor_rows=[];loss=0
            for anchor in anchors:
                _,final=call(config,anchor['sr'],1.)
                measured=np.array(anchor['measured'])
                unit=np.maximum(np.abs(np.spacing(measured.astype(np.float32))).astype(float),2**-24)
                error=(final[:5]-measured)/unit;loss+=float(np.mean(error*error))
                anchor_rows.append({'sample_rate':anchor['sr'],'coefficients':final[:5].tolist(),
                                    'error_float_units':error.tolist()})
            ranked.append({**config,'anchor_loss':loss,'anchors':anchor_rows})
        ranked.sort(key=lambda r:r['anchor_loss'])
        all_ranked=ranked
        if activation_search:
            # Preserve all32 candidates within4x the best anchor loss and with
            # nontrivial float interpolation; compare3 explicit activation rules.
            eligible=[r for r in ranked if r['anchor_loss']<=4*ranked[0]['anchor_loss']
                      and r['bandwidth']==1.893 and r['interpolation']!=0]
            ranked=[dict(r,activation=activation) for r in eligible for activation in range(3)]
        selected_noise=ranked if activation_search else ranked[:16]
        report={'scope':'Bounded320-candidate coefficient arithmetic grid. C100 anchors prune to16; '
            'both rates of new history noise rank candidates; stereo tones excluded from selection. '
            'Quiet noise is an amplitude-scaled training sequence. Raw absolute and reference-static '
            'delta-cancelled sample errors are reported separately. No normalization/alignment.',
            'header_sha256':sha(header),'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),
            'counts':{'declared_candidates':len(configurations),'anchor_groups':len(anchors),'noise_selected':len(selected_noise)},
            'all_anchor_candidates':all_ranked,'candidates':[]}
        if activation_search:
            report['scope']='Bounded extension:32 coefficient variants within4x the best C100 anchor loss, '
            report['scope']+='each with3 activation hypotheses (always coefficient filter; zero-gain identity; '
            report['scope']+='zero-gain identity plus activation reset). Rank noise only; validate stereo tones. '
            report['scope']+='Raw absolute and reference-static delta cancellation are separate diagnostics; no normalization or time alignment.'
        for candidate in selected_noise:
            rows=[];noise_loss=0
            for rate in RATES:
                folder=OUT/f'history-reference-{rate}'
                x=np.ascontiguousarray(wavfile.read(folder/'baseline/noise.wav')[1].astype(float))
                static=wavfile.read(folder/'static_low/noise.wav')[1][-rate:].astype(float)
                pstatic,final_static=call(candidate,rate,.04,x,event_frame(rate))
                for history,initial in [('static_low',.04),('up_from_zero',0.),('down_from_high',.86)]:
                    predicted,final=call(candidate,rate,initial,x,event_frame(rate))
                    target=wavfile.read(folder/history/'noise.wav')[1][-rate:].astype(float)
                    delta=static+(predicted[-rate:]-pstatic[-rate:])
                    dm=metrics(delta,target);am=metrics(predicted[-rate:],target)
                    if history!='static_low':noise_loss+=dm['rms_error']**2
                    rows.append({'sample_rate':rate,'probe':'noise.wav','history':history,
                        'absolute':am,'delta_cancelled':dm,'final_coefficients':final[:5].tolist(),
                        'final_frequency':float(final[5]),'final_gain_db':float(final[6])})
            report['candidates'].append({**candidate,'noise_delta_loss':noise_loss,'rows':rows})
        report['candidates'].sort(key=lambda r:r['noise_delta_loss'])
        # The baseline root formula is evaluated alongside selected candidates.
        selected=report['candidates'][:3]
        baseline={'calc':0,'amplitude':0,'reciprocal':1,'bandwidth':1.893,'interpolation':0,'baseline':True,'rows':[]}
        selected=selected+[baseline]
        for candidate in selected:
            if 'rows' not in candidate:candidate['rows']=[]
            for rate,probe in itertools.product(RATES,('quiet_noise.wav','stereo_tones.wav')):
                folder=OUT/f'history-reference-{rate}'
                x=np.ascontiguousarray(wavfile.read(folder/'baseline'/probe)[1].astype(float))
                static=wavfile.read(folder/'static_low'/probe)[1][-rate:].astype(float)
                pstatic,_=call(candidate,rate,.04,x,event_frame(rate))
                for history,initial in [('static_low',.04),('up_from_zero',0.),('down_from_high',.86)]:
                    predicted,final=call(candidate,rate,initial,x,event_frame(rate))
                    target=wavfile.read(folder/history/probe)[1][-rate:].astype(float)
                    delta=static+(predicted[-rate:]-pstatic[-rate:])
                    candidate['rows'].append({'sample_rate':rate,'probe':probe,'history':history,
                        'absolute':metrics(predicted[-rate:],target),'delta_cancelled':metrics(delta,target),
                        'final_coefficients':final[:5].tolist()})
        report['baseline']=baseline
        (OUT/('coefficient-activation-search.json' if activation_search else 'coefficient-update-search.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'anchor_best':ranked[:2],'noise_best':report['candidates'][:1]},indent=2),flush=True)


def schedule16():
    """Exactly16 schedule/math combinations; rank endpoint noise only."""
    code=CPP.replace('int mode,int activation,double*final)', 'int mode,int activation,int schedule,double*final)')
    code=code.replace('const size_t phase=i&31u;\n  if(phase==0)',
        'const size_t phase=i&31u,phase64=i&63u;\n  if((schedule==1 || schedule==3)?phase64==0:phase==0)')
    code=code.replace('if(mode==1)state[k]+=delta[k];',
        'if(mode==1 && (schedule!=1 || phase64<32))state[k]+=delta[k];')
    (OUT/'helper-schedule16.cpp').write_text(code)
    labels=('float_linear32_update32','float_linear32_hold32_update64',
            'float_onepole32_update32','float_onepole32_update64')
    configs=[{'calc':calc,'amplitude':amp,'schedule':schedule,'label':labels[schedule],
              'mode':1 if schedule<2 else 2} for calc,amp,schedule in itertools.product((0,1),(0,2),range(4))]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-schedule16-') as temp:
        temp=Path(temp);cpp=temp/'helper.cpp';cpp.write_text(code);library=temp/'helper.dylib'
        header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
        subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(header.parent),str(cpp),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).simulate;api.restype=None
        vector=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_double,ctypes.c_float,
            ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,
            ctypes.c_int,ctypes.c_int,ctypes.c_int,vector]
        def call(config,rate,x,initial,event):
            out=np.empty_like(x);final=np.empty(7)
            api(len(x),x.ctypes.data,out.ctypes.data,rate,initial,event,config['calc'],config['amplitude'],1,
                1.893,config['mode'],2,config['schedule'],final)
            return out,final
        for config in configs:
            loss=0;cases=[]
            for rate,history in itertools.product(RATES,('static_low','up_from_zero','down_from_high')):
                initial={'static_low':.04,'up_from_zero':0.,'down_from_high':.86}[history]
                folder=OUT/f'history-reference-{rate}'
                x=np.ascontiguousarray(wavfile.read(folder/'baseline/noise.wav')[1].astype(float))
                target=wavfile.read(folder/history/'noise.wav')[1][-rate:].astype(float)
                out,final=call(config,rate,x,initial,event_frame(rate));m=metrics(out[-rate:],target)
                loss+=m['rms_error']**2
                cases.append({'sample_rate':rate,'history':history,'probe':'noise.wav','window':'last_second',
                    **m,'final_coefficients':final[:5].tolist()})
            rows.append({**config,'noise_absolute_loss':loss,'cases':cases})
        rows.sort(key=lambda r:r['noise_absolute_loss'])
        baseline={'calc':0,'amplitude':0,'mode':0,'schedule':0,'label':'existing_double_linear32','cases':[]}
        for config in rows[:3]+[baseline]:
            for rate,history,probe in itertools.product(RATES,('static_low','up_from_zero','down_from_high'),
                                                       ('quiet_noise.wav','stereo_tones.wav')):
                folder=OUT/f'history-reference-{rate}';initial={'static_low':.04,'up_from_zero':0.,'down_from_high':.86}[history]
                x=np.ascontiguousarray(wavfile.read(folder/'baseline'/probe)[1].astype(float))
                target=wavfile.read(folder/history/probe)[1][-rate:].astype(float)
                out,_=call(config,rate,x,initial,event_frame(rate))
                config['cases'].append({'sample_rate':rate,'history':history,'probe':probe,'window':'last_second',
                                        **metrics(out[-rate:],target)})
            # Separate event phase/control timing checks were not used to rank.
            for alignment,event in [('aligned',107264),('odd',107239)]:
                for probe in ('noise.wav','stereo_tones.wav'):
                    folder=OLD/'color-schedule/reference-96000'
                    x=np.ascontiguousarray(wavfile.read(folder/(alignment+'_baseline')/probe)[1].astype(float))
                    target=wavfile.read(folder/(alignment+'_color')/probe)[1].astype(float)
                    out,_=call(config,96000,x,.86,event)
                    for label,count in [('first20ms',1920),('first250ms',24000)]:
                        config['cases'].append({'sample_rate':96000,'history':alignment+'_dynamic','probe':probe,
                            'window':label,**metrics(out[event:event+count],target[event:event+count])})
    report={'scope':'Exactly16 variants:4 coefficient schedules x2 target math precisions x2 amplitude '
        'formulas. BW1.893/common reciprocal/Color0 identity+activation reset fixed. Noise endpoint '
        'raw absolute RMS ranks; stereo tones and separate aligned/odd dynamic events validate. '
        'No fitting of constants, normalization, or time alignment. All inputs are reused regression data.',
        'helper_sha256':hashlib.sha256(code.encode()).hexdigest(),'header_sha256':sha(header),
        'candidate_count':len(configs),'candidates':rows,'baseline':baseline}
    (OUT/'schedule16-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([{k:r[k] for k in ('calc','amplitude','schedule','label','noise_absolute_loss')} for r in rows],indent=2),flush=True)


def verify_header():
    """Prove focused handler equality to the selected research helper."""
    wrapper=r'''
#include "ColorCoefficientCandidate.h"
extern "C" void simulate_header(size_t n,const double*input,double*output,double rate,
 float initial,size_t event,double*final){
 fatstackResearch::ColorCoefficientCandidate handler;
 float fs=40.f,gs=0.f,decay=rate==44100?.99773406982421875f:.99896240234375f;
 double memory[2][4]={{0}};std::array<float,5> last{};
 for(size_t i=0;i<n;i++){
  float raw=i<event?initial:.04f;
  fs=smooth(fs,handler.frequency(raw),decay);gs=smooth(gs,8.f*raw,decay);
  handler.beginSample(rate,fs,gs,raw,i,i==0);last=handler.coefficients();
  for(size_t ch=0;ch<2;ch++){
   const double x=input[2*i+ch];auto&s=memory[ch];
   double y=double(last[0])*x+double(last[1])*s[0]+double(last[2])*s[1]-double(last[3])*s[2]-double(last[4])*s[3];
   s[1]=s[0];s[0]=x;s[3]=s[2];s[2]=y;output[2*i+ch]=y;
  }
  handler.endSample();
 }
 for(size_t k=0;k<5;k++)final[k]=last[k];final[5]=fs;final[6]=gs;
}
'''
    source=CPP+wrapper
    (OUT/'helper-header-verification.cpp').write_text(source)
    cases=[];maximum=0.;coefficient_maximum=0.;sample_count=0
    with tempfile.TemporaryDirectory(prefix='fatstack-color-header-') as temp:
        temp=Path(temp);cpp=temp/'check.cpp';cpp.write_text(source);library=temp/'helper.dylib'
        public=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
        subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(public.parent),'-I',str(OUT),str(cpp),'-o',str(library)],check=True)
        lib=ctypes.CDLL(str(library));original=lib.simulate;header=lib.simulate_header
        pointer=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        original.restype=header.restype=None
        original.argtypes=[ctypes.c_size_t,pointer,pointer,ctypes.c_double,ctypes.c_float,ctypes.c_size_t,
            ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_int,ctypes.c_int,pointer]
        header.argtypes=[ctypes.c_size_t,pointer,pointer,ctypes.c_double,ctypes.c_float,ctypes.c_size_t,pointer]
        for rate,probe,initial,offset in itertools.product(RATES,('noise.wav','stereo_tones.wav'),(0.,.04,.86),(0,7)):
            x=np.ascontiguousarray(wavfile.read(OUT/f'history-reference-{rate}/baseline'/probe)[1].astype(float))
            event=event_frame(rate)+offset;a=np.empty_like(x);b=np.empty_like(x);fa=np.empty(7);fb=np.empty(7)
            original(len(x),x,a,rate,initial,event,1,2,1,1.893,1,2,fa)
            header(len(x),x,b,rate,initial,event,fb)
            error=float(np.max(abs(a-b)));ce=float(np.max(abs(fa-fb)))
            maximum=max(maximum,error);coefficient_maximum=max(coefficient_maximum,ce);sample_count+=a.size
            cases.append({'sample_rate':rate,'probe':probe,'initial_color':initial,'event_frame':event,
                          'raw_audio_maximum_difference':error,'final_coefficient_and_control_maximum_difference':ce})
    report={'status':'PASS' if maximum==0 and coefficient_maximum==0 else 'FAIL',
        'scope':'Focused header versus selected research helper, strict arithmetic. This proves code '
                'equivalence on these cases, not reference-plugin accuracy or all host/platform behavior.',
        'sample_comparisons':sample_count,'case_count':len(cases),'raw_audio_maximum_difference':maximum,
        'coefficient_and_control_maximum_difference':coefficient_maximum,
        'header_sha256':sha(OUT/'ColorCoefficientCandidate.h'),'public_math_sha256':sha(public),
        'helper_sha256':hashlib.sha256(source.encode()).hexdigest(),'cases':cases}
    (OUT/'header-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2),flush=True)
    if report['status']!='PASS':raise ValueError('Header differs from selected helper')


def provenance():
    """Capture post-run hashes and retain both actual helper source versions."""
    current=OUT/'helper-activation.cpp';current.write_text(CPP)
    original=CPP.replace(',int activation){\n if(activation && db==0.)return {1,0,0,0,0};','){' )
    original=original.replace('int calc,int amp,int reciprocal,double bw,int mode,int activation,double*final)',
                              'int calc,int amp,int reciprocal,double bw,int mode,double*final)')
    original=original.replace('double memory[2][4]={{0}};float previous=initial;', 'double memory[2][4]={{0}};')
    original=original.replace('coefficient(rate,fs,gs,bw,calc,amp,reciprocal,activation)',
                              'coefficient(rate,fs,gs,bw,calc,amp,reciprocal)')
    reset='''  if(i==0 || (activation==2 && previous==0.f && value!=0.f)){
   start=end=coefficient(rate,fs,gs,bw,calc,amp,reciprocal);
   for(size_t k=0;k<5;k++){target[k]=state[k]=float(end[k]);delta[k]=0;}
  }'''
    original=original.replace(reset,'  if(i==0){start=end;for(size_t k=0;k<5;k++){state[k]=target[k];delta[k]=0;}}')
    original=original.replace('  previous=value;\n','')
    expected=json.loads((OUT/'coefficient-update-search.json').read_text())['helper_sha256']
    reconstructed=hashlib.sha256(original.encode()).hexdigest()
    if reconstructed!=expected:raise ValueError('Original helper reconstruction does not match recorded hash')
    first=OUT/'helper-coefficient-search.cpp';first.write_text(original)
    files=[Path(__file__).resolve(),ROOT/'plugins/Fatstack/src/FastApproxMath.h',
           OLD/'dynamics/fastapprox_helpers/portable.c',OLD/'dynamics/fastapprox_helpers/libportable.dylib',
           OLD/'linear/color-rational-noise-coefficients.json',current,first]
    files+=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='provenance.json'
                  and p.suffix in ('.json','.wav','.md','.cpp','.h'))
    files+=sorted(p for rate in RATES for p in (OLD/f'automation/suite/input-{rate}').glob('*.wav'))
    spectrum=ROOT/'measurements/model-v2-2026-12-14/spectrum'
    files+=[spectrum/f'reference-{rate}/F0_C{color}_G0/quiet_fullband_noise.wav'
            for rate in RATES for color in (0,100)]
    files+=[OLD/f'color-schedule/reference-96000/{alignment}_{role}/{probe}'
            for alignment,role,probe in itertools.product(('aligned','odd'),('baseline','color'),
                                                          ('noise.wav','stereo_tones.wav'))]
    files+=sorted((OLD/'color-schedule/reference-96000').glob('*/manifest.json'))
    record={'scope':'Hashes captured after the runs. Input/reference content, plans, research sources, '
        'and public math dependencies are frozen here. Host/reference binary hashes are post-run observations, '
        'not render-time attestations. No proprietary source/binary inspection beyond file hashing.',
        'files':{str(p.relative_to(ROOT)):sha(p) for p in dict.fromkeys(files)},
        'post_run_host_sha256':sha(HOST),
        'post_run_reference_binaries':{str(p):sha(p) for p in (REFERENCE/'Contents/MacOS').iterdir() if p.is_file()},
        'original_helper_reconstruction_matches_recorded_sha256':True}
    (OUT/'provenance.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({'files_hashed':len(record['files']),'original_helper_sha256':reconstructed,
                      'current_helper_sha256':sha(current)},indent=2),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--render-history',action='store_true');p.add_argument('--analyze-history',action='store_true')
    p.add_argument('--fit-history',action='store_true')
    p.add_argument('--search-coefficients',action='store_true')
    p.add_argument('--activation-search',action='store_true')
    p.add_argument('--provenance',action='store_true')
    p.add_argument('--schedule16',action='store_true')
    p.add_argument('--verify-header',action='store_true')
    a=p.parse_args()
    if a.render_history:render_history()
    if a.analyze_history:analyze_history()
    if a.fit_history:fit_history_coefficients()
    if a.search_coefficients:search_coefficient_updates()
    if a.activation_search:search_coefficient_updates(True)
    if a.schedule16:schedule16()
    if a.verify_header:verify_header()
    if a.provenance:provenance()


if __name__=='__main__':main()
