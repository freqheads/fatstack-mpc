#!/usr/bin/env python3
"""Silence-gap discriminator for persistent Color endpoint/state history."""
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


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v4-2026-12-15/color'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATE=96000
SEED=2026121504
GAPS=(.125,.25,.5,.75,1.25)
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
using D=std::array<double,5>;
using F=std::array<float,5>;
float smooth(float s,float t,float d){float n=std::fma(d,s-t,t);return n==s?t:n;}
float frequency(float c){return c<=0?40.f:40.f+6680.f*fatstackMath::pow(c,3.219f);}
D target(double rate,float fs,float gs,int amp,int norm){
 const double wd=6.283185307179586476925286766559*std::min(double(fs),rate*.45)/rate;
 if(amp<0){
  const double s=std::sin(wd),c=std::cos(wd),A=std::pow(10.,double(gs)/40.);
  const double a=s*std::sinh(std::log(2.)/2.*1.893*wd/s),scale=1./(1.+a/A);
  return {(1.+a*A)*scale,-2.*c*scale,(1.-a*A)*scale,-2.*c*scale,(1.-a/A)*scale};
 }
 if(gs==0)return {1,0,0,0,0};
 float A=float(std::pow(10.,double(gs)/40.));
 if(amp==1)A=std::pow(10.f,gs*.025f);
 if(amp==2)A=std::pow(10.f,gs/40.f);
 if(amp==3)A=std::sqrt(fatstackMath::decibels(gs));
 const float w=float(wd),s=std::sin(w),c=std::cos(w);
 const float alpha=s*std::sinh(float(std::log(2.))*.5f*1.893f*w/s),divisor=1.f+alpha/A,scale=1.f/divisor;
 F raw={1.f+alpha*A,-2.f*c,1.f-alpha*A,-2.f*c,1.f-alpha/A};D out;
 for(size_t k=0;k<5;k++)out[k]=norm?raw[k]/divisor:raw[k]*scale;
 return out;
}
extern "C" void run(size_t n,const double*input,double*output,double rate,float before,size_t event,
 int amp,int norm,double*final,double*stability){
 float decay=std::exp(-1./(.01*rate));
 if(rate==44100)decay=.99773406982421875f;
 if(rate==48000)decay=.997920989990234375f;
 if(rate==96000)decay=.99896240234375f;
 float fs=40,gs=0,previous=before;
 F currentF={1,0,0,0,0},targetF=currentF,delta={0};D start={1,0,0,0,0},end=start,current=start;
 double memory[2][4]={{0}};
 stability[0]=stability[1]=stability[2]=1e300;stability[3]=-1;stability[4]=stability[5]=0;
 for(size_t i=0;i<n;i++){
  float color=i<event?before:.04f;
  fs=smooth(fs,frequency(color),decay);gs=smooth(gs,8.f*color,decay);
  size_t phase=i&31u;
  if(phase==0){
   start=end;end=target(rate,fs,gs,amp,norm);
   for(size_t k=0;k<5;k++){targetF[k]=float(end[k]);delta[k]=(targetF[k]-currentF[k])*(1.f/32.f);}
  }
  if(i==0 || (amp>=0 && previous==0 && color!=0)){
   start=end=target(rate,fs,gs,amp,norm);
   for(size_t k=0;k<5;k++){targetF[k]=currentF[k]=float(end[k]);delta[k]=0;}
  }
  for(size_t k=0;k<5;k++)current[k]=amp<0?start[k]+double(phase)/32.*(end[k]-start[k]):currentF[k];
  double dc=1.+current[3]+current[4],ny=1.-current[3]+current[4],radiusMargin=1.-std::abs(current[4]);
  stability[0]=std::min(stability[0],dc);stability[1]=std::min(stability[1],ny);stability[2]=std::min(stability[2],radiusMargin);
  if(stability[3]<0 && !(dc>0 && ny>0 && radiusMargin>0)){
   stability[3]=double(i);stability[4]=current[3];stability[5]=current[4];
  }
  if(input && output)for(size_t ch=0;ch<2;ch++){
   const double x=input[2*i+ch];auto&s=memory[ch];
   const double y=current[0]*x+current[1]*s[0]+current[2]*s[1]-current[3]*s[2]-current[4]*s[3];
   s[1]=s[0];s[0]=x;s[3]=s[2];s[2]=y;output[2*i+ch]=y;
  }
  for(size_t k=0;k<5;k++)currentF[k]+=delta[k];
  previous=color;
 }
 for(size_t k=0;k<5;k++)final[k]=current[k];final[5]=fs;final[6]=gs;
}
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def quantize64(seconds):
    return round(seconds*RATE/64)*64


def plan():
    cases=[]
    for name,initial,final in [('static',.04,.04),('repeat',.04,.04),('up',0.,.04),
                               ('down',.86,.04),('baseline',0.,0.)]:
        cases.append({'name':name,'parameters':{'0':0.,'1':initial,'2':.5},
            'events':[{'frame':quantize64(.35),'parameters':{'1':final}}]})
    return {'cases':cases}


def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    folder=OUT/'gap-input-96000'
    if folder.exists():raise FileExistsError(folder)
    folder.mkdir()
    rng=np.random.default_rng(SEED)
    prefill=quantize64(.9);burst=quantize64(.45)
    first=rng.normal(size=(prefill,2));first*=.12/np.max(abs(first))
    active=rng.normal(size=(burst-128,2));active*=.12/np.max(abs(active))
    arrays=[first];metadata=[];offset=prefill
    for gap in GAPS:
        count=quantize64(gap)
        arrays.append(np.zeros((count,2)));offset+=count
        current=np.zeros((burst,2));current[0]=(.125,-.09375);current[128:]=active
        arrays.append(current)
        metadata.append({'requested_gap_seconds':gap,'gap_frames':count,'gap_begin_frame':offset-count,
            'pulse_frame':offset,'pulse_mod64':offset%64,'burst_end_frame':offset+burst,'burst_frames':burst})
        offset+=burst
    audio=np.concatenate(arrays).astype(np.float32)
    no_pulse=audio.copy()
    for m in metadata:no_pulse[m['pulse_frame']]=0
    wavfile.write(folder/'with-pulses.wav',RATE,audio)
    wavfile.write(folder/'without-pulses.wav',RATE,no_pulse)
    manifest={'sample_rate':RATE,'frames':len(audio),'seed':SEED,'source':'new deterministic noise',
        'prefill_frames':prefill,'control_event_frame':quantize64(.35),'gaps':metadata,
        'files':{p.name:sha(p) for p in folder.glob('*.wav')}}
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OUT/'gap-plan-reference.json').write_text(json.dumps(plan(),indent=2)+'\n')


def render():
    destination=OUT/'gap-reference-96000'
    if destination.exists():raise FileExistsError(destination)
    subprocess.run([str(HOST),'--plugin',str(REFERENCE),'--input',str(OUT/'gap-input-96000'),
        '--output',str(destination),'--plan',str(OUT/'gap-plan-reference.json'),
        '--sample-rate',str(RATE),'--block-size','128'],check=True)


def metrics(a,b):
    error=a-b
    return {'max_abs_error':float(np.max(abs(error))),'rms_error':float(np.sqrt(np.mean(error*error))),
        'relative_rms_error_db':float(20*np.log10(max(np.linalg.norm(error),1e-30)/max(np.linalg.norm(b),1e-30))),
        'bitwise_equal':bool(np.array_equal(a,b))}


def analyze():
    manifest=json.loads((OUT/'gap-input-96000/manifest.json').read_text())
    if json.loads((OUT/'gap-plan-reference.json').read_text())!=plan():raise ValueError('Plan drift')
    for name,digest in manifest['files'].items():
        if sha(OUT/'gap-input-96000'/name)!=digest:raise ValueError('Input content drift')
    arrays={};hashes={}
    for case in plan()['cases']:
        meta=json.loads((OUT/'gap-reference-96000'/case['name']/'manifest.json').read_text())
        if meta['sample_rate']!=RATE or meta['buffer_size']!=128 or meta['normalized_parameters']!=case['parameters']:
            raise ValueError('Reference parameter/rate/block metadata drift')
        if meta['automation_events']!=case['events']:raise ValueError('Reference event metadata drift')
        for file in ('with-pulses.wav','without-pulses.wav'):
            p=OUT/'gap-reference-96000'/case['name']/file;rate,a=wavfile.read(p)
            if rate!=RATE or a.shape!=(manifest['frames'],2) or not np.isfinite(a).all():raise ValueError(p)
            arrays[case['name'],file]=a.astype(float);hashes[str(p.relative_to(ROOT))]=sha(p)
    rows=[];feedthrough=[]
    for gap in manifest['gaps']:
        onset=gap['pulse_frame'];end=gap['burst_end_frame']
        baseline=arrays['baseline','with-pulses.wav']-arrays['baseline','without-pulses.wav']
        base_increment=baseline[onset]
        for history in ('static','repeat','up','down'):
            y=arrays[history,'with-pulses.wav'];zero=arrays[history,'without-pulses.wav']
            increment=(y-zero)[onset]
            feedthrough.append({'history':history,**gap,'increment':increment.tolist(),
                'baseline_increment':base_increment.tolist(),'b0_ratio':(increment/base_increment).tolist(),
                'last128_gap_output_peak':float(np.max(abs(y[onset-128:onset])))})
            if history=='static':continue
            target=arrays['static','with-pulses.wav']
            for label,begin,stop in [('last128_gap',onset-128,onset),('first128_pulse',onset,onset+128),
                ('first20ms',onset,onset+1920),('last200ms_noise',end-19200,end),('whole_burst',onset,end)]:
                rows.append({'history':history,'gap_seconds':gap['gap_frames']/RATE,'pulse_frame':onset,
                             'window':label,'begin':begin,'end':stop,**metrics(y[begin:stop],target[begin:stop])})
    report={'scope':'Fresh-seed96kHz F0/G0 reference-only state/endpoint discriminator, static/up/down '
        'Color.04 histories. Paired no-pulse recordings cancel preexisting tails only for feedthrough '
        'diagnostics. Raw waveform differences are unnormalized and unaligned. Long1.25s gap is an '
        'idle/reset control, not assumed to preserve activation state. No coefficient fitting.',
        'sample_rate':RATE,'seed':SEED,'event_frame':manifest['control_event_frame'],
        'source_sha256':sha(Path(__file__).resolve()),'plan_sha256':sha(OUT/'gap-plan-reference.json'),
        'input_manifest':manifest,'reference_sha256':hashes,
        'reference_peak':max(float(np.max(abs(a))) for a in arrays.values()),'rows':rows,'feedthrough':feedthrough}
    (OUT/'gap-results.json').write_text(json.dumps(report,indent=2)+'\n')
    for row in rows:
        if row['window'] in ('last128_gap','first128_pulse','last200ms_noise'):
            print(json.dumps(row),flush=True)


def variants():
    """Eight target-math variants; domain failures prohibit adoption."""
    names=('double_pow_cast','float_pow_multiply','float_pow_divide','sqrt_public_db')
    configs=[{'amplitude':a,'normalization':n,'amplitude_name':names[a],
              'normalization_name':'divide_each' if n else 'common_reciprocal',
              'previous_control':a in (0,3)} for a,n in itertools.product(range(4),range(2))]
    bases=(8000,11025,16000,22050,24000,32000,44100,48000,88200,96000,176400,192000,352800,384000)
    domain_rates=sorted({r*m for r,m in itertools.product(bases,(1,2,4,8))})
    reference=json.loads((OUT/'gap-results.json').read_text())
    selected_gap=next(g for g in reference['input_manifest']['gaps'] if g['requested_gap_seconds']==.75)
    observed={h:float(np.mean(next(x['b0_ratio'] for x in reference['feedthrough']
        if x['history']==h and x['requested_gap_seconds']==.75))) for h in ('static','down')}
    (OUT/'target-variants.cpp').write_text(CPP)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='fatstack-color-v4-') as temp:
        temp=Path(temp);cpp=temp/'test.cpp';cpp.write_text(CPP);library=temp/'helper.dylib'
        public=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
        subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(public.parent),str(cpp),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).run;api.restype=None
        vector=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        api.argtypes=[ctypes.c_size_t,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_double,ctypes.c_float,
                      ctypes.c_size_t,ctypes.c_int,ctypes.c_int,vector,vector]
        def call(config,rate,initial,event,count,source=None):
            final=np.empty(7);stability=np.empty(6);output=None if source is None else np.empty_like(source)
            api(count,None if source is None else source.ctypes.data,
                None if output is None else output.ctypes.data,rate,initial,event,
                config['amplitude'],config['normalization'],final,stability)
            return output,final,stability
        baseline={'amplitude':-1,'normalization':0,'amplitude_name':'existing_double_coefficients',
                  'normalization_name':'double_common_reciprocal'}
        for config in configs+[baseline]:
            domain=[]
            for rate,initial in itertools.product(domain_rates,(.04,.86,0.)):
                _,final,s=call(config,rate,initial,int(rate*.1),int(rate*.4))
                end_poles=np.roots([1.,final[3],final[4]])
                bad=None if s[3]<0 else {'frame':int(s[3]),'a1':float(s[4]),'a2':float(s[5]),
                    'maximum_pole_radius':float(max(abs(np.roots([1.,s[4],s[5]]))))}
                domain.append({'sample_rate':rate,'history':[initial,.04],
                    'minimum_jury_margins':s[:3].tolist(),'first_unstable_or_marginal':bad,
                    'endpoint_coefficients':final[:5].tolist(),
                    'endpoint_maximum_pole_radius':float(max(abs(end_poles))),
                    'strictly_stable_every_checked_sample':bool(s[3]<0)})
            result={**config,'domain':domain,'domain_failures':sum(not x['strictly_stable_every_checked_sample'] for x in domain),
                    'audio':[],'feedthrough_selection_loss':0.}
            result['passes_declared_stability_grid']=result['domain_failures']==0
            result['is_existing_baseline']=config['amplitude']<0
            # Audio below is diagnostic at96k only. No failing-domain variant
            # is eligible for production even if its native-rate error improves.
            source=np.ascontiguousarray(wavfile.read(OUT/'gap-reference-96000/baseline/with-pulses.wav')[1].astype(float))
            for history,initial in [('static',.04),('up',0.),('down',.86)]:
                output,final,s=call(config,RATE,initial,reference['event_frame'],len(source),source)
                target_audio=wavfile.read(OUT/f'gap-reference-96000/{history}/with-pulses.wav')[1].astype(float)
                if s[3]>=0:raise ValueError('A diagnostic audio trajectory is unstable at96k')
                if history in observed:
                    result['feedthrough_selection_loss']+=((final[0]-observed[history])/2**-23)**2
                result.setdefault('b0_endpoints',{})[history]=float(final[0])
                for gap in reference['input_manifest']['gaps']:
                    onset=gap['pulse_frame'];end=gap['burst_end_frame']
                    for label,begin,stop in [('first128_pulse',onset,onset+128),('last200ms_noise',end-19200,end)]:
                        result['audio'].append({'history':history,'gap_seconds':gap['gap_frames']/RATE,
                            'window':label,**metrics(output[begin:stop],target_audio[begin:stop])})
            rows.append(result)
    candidates=sorted(rows[:-1],key=lambda r:r['feedthrough_selection_loss'])
    report={'scope':'Eight discrete amplitude/normalization variants of the coefficient research hypothesis. '
        'Old double-pow and sqrt-public-db versions are controls, not revived production candidates. '
        'Any failure of per-sample pole/Jury stability disqualifies production.96k audio is diagnostic '
        'only. Leading pulse feedthrough selects; subsequent fresh-noise segment validates without '
        'fitting constants, gain normalization, or alignment. Domain test is a finite grid, not a universal proof.',
        'amplitude_names':names,'candidate_count':len(configs),'domain_raw_base_rates':bases,
        'domain_internal_factors':[1,2,4,8],'domain_rates':domain_rates,
        'domain_cases_per_model':len(domain_rates)*3,'observed_b0_mean':observed,
        'selection_gap':selected_gap,'public_math_sha256':sha(public),
        'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),'source_sha256':sha(Path(__file__).resolve()),
        'gap_results_sha256':sha(OUT/'gap-results.json'),
        'candidates':candidates,'baseline':rows[-1],
        'production_status':'All research variants require full stability and independent all-rate validation; no adoption from96k audio alone.'}
    (OUT/'target-variant-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([{'amplitude':r['amplitude_name'],'normalization':r['normalization_name'],
        'domain_failures':r['domain_failures'],'feedthrough_selection_loss':r['feedthrough_selection_loss'],
        'b0':r['b0_endpoints']} for r in candidates],indent=2),flush=True)
    print('baseline domain failures',rows[-1]['domain_failures'],flush=True)


def band_stability():
    """Requested finite-band precondition; stop immediately on any failure."""
    original=ROOT/'measurements/sample-accuracy-2026-12-15/linear-v3/ColorCoefficientCandidate.h'
    code=r'''
#include "ColorCoefficientCandidate.h"
#include <cmath>
extern "C" int check(double rate,float before,float after,double*out){
 fatstackResearch::ColorCoefficientCandidate c;float fs=40,gs=0;
 float decay=std::exp(-1./(.01*rate));
 if(rate==44100)decay=.99773406982421875f;
 if(rate==48000)decay=.997920989990234375f;
 if(rate==96000)decay=.99896240234375f;
 const size_t count=size_t(rate*.4),event=size_t(rate*.1);
 out[0]=out[1]=out[2]=1e300;
 for(size_t n=0;n<count;n++){
  float raw=n<event?before:after,ft=c.frequency(raw),gt=8.f*raw,old=fs;
  fs=std::fma(decay,fs-ft,ft);if(fs==old)fs=ft;
  old=gs;gs=std::fma(decay,gs-gt,gt);if(gs==old)gs=gt;
  c.beginSample(rate,fs,gs,raw,n,n==0);
  const auto&v=c.coefficients();
  const double dc=1.+double(v[3])+double(v[4]);
  const double ny=1.-double(v[3])+double(v[4]);
  const double margin=1.-std::abs(double(v[4]));
  out[0]=std::min(out[0],dc);out[1]=std::min(out[1],ny);out[2]=std::min(out[2],margin);
  if(!(dc>0 && ny>0 && margin>0)){
   out[3]=double(n+1);out[4]=fs;out[5]=gs;
   for(int k=0;k<5;k++)out[6+k]=v[k];return 1;
  }
  c.endSample();
 }
 out[3]=double(count);return 0;
}
'''
    (OUT/'band-stability.cpp').write_text(code)
    rates=(44100,48000,88200,96000);cases=[];counterexample=None
    with tempfile.TemporaryDirectory(prefix='fatstack-color-band-') as temp:
        temp=Path(temp);source=temp/'check.cpp';source.write_text(code);library=temp/'check.dylib'
        public=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
        subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib',
            '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
            '-I',str(original.parent),'-I',str(public.parent),str(source),'-o',str(library)],check=True)
        api=ctypes.CDLL(str(library)).check;api.restype=ctypes.c_int
        api.argtypes=[ctypes.c_double,ctypes.c_float,ctypes.c_float,
                      np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')]
        for rate,target_index,before in itertools.product(rates,range(129),(0.,.5,1.)):
            target=target_index/128;out=np.zeros(11)
            failed=api(rate,before,target,out)
            row={'sample_rate':rate,'before':before,'after':target,'checked_coefficient_samples':int(out[3]),
                'minimum_jury_margins':out[:3].tolist(),'strictly_stable':not bool(failed)}
            if failed:
                row.update({'first_failed_frame':int(out[3])-1,'frequency_state':float(out[4]),
                            'gain_state_db':float(out[5]),'failed_coefficients':out[6:11].tolist(),
                            'maximum_pole_radius':float(max(abs(np.roots([1.,out[9],out[10]]))))})
                counterexample=row
            cases.append(row)
            if failed:break
    report={'scope':'Per-sample strict Jury test of the unchanged v3 research candidate only within the '
        'proposed guarded44.1..96kHz band.4 declared rates x129 targetColors x3 startingColors; '
        '0.1s initial control then0.3s final control. Immediate stop on any counterexample. This finite '
        'grid is not a continuous-domain proof or permission to alter production.',
        'planned_case_count':len(rates)*129*3,'completed_case_count':len(cases),
        'coefficient_samples_checked':sum(c['checked_coefficient_samples'] for c in cases),
        'status':'REJECT' if counterexample else 'PASS_FINITE_GRID',
        'counterexample':counterexample,'rates':rates,'candidate_sha256':sha(original),
        'public_math_sha256':sha(public),'helper_sha256':hashlib.sha256(code.encode()).hexdigest(),
        'source_sha256':sha(Path(__file__).resolve()),'cases':cases}
    (OUT/'guarded-band-stability.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2),flush=True)


def provenance():
    snapshot=OUT/'source-snapshot.py';snapshot.write_bytes(Path(__file__).resolve().read_bytes())
    dependencies=[Path(__file__).resolve(),ROOT/'plugins/Fatstack/src/FastApproxMath.h',
        ROOT/'measurements/sample-accuracy-2026-12-15/linear-v3/ColorCoefficientCandidate.h']
    files=dependencies+sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='provenance.json'
        and p.suffix in ('.py','.cpp','.json','.wav','.md','.h'))
    record={'scope':'Post-run content hashes. Source snapshot, public-math/candidate dependencies, '
        'plans, inputs, references, and reports are preserved. Host/reference binary hashes below '
        'are post-run observations, not render-time attestations.',
        'files':{str(p.relative_to(ROOT)):sha(p) for p in dict.fromkeys(files)},
        'post_run_host_sha256':sha(HOST),
        'post_run_reference_binary_sha256':{str(p):sha(p) for p in (REFERENCE/'Contents/MacOS').iterdir() if p.is_file()}}
    (OUT/'provenance.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Provenance files:',len(record['files']),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('generate','render','analyze','variants','band-stability','provenance'):p.add_argument('--'+flag,action='store_true')
    a=p.parse_args()
    if a.generate:generate()
    if a.render:render()
    if a.analyze:analyze()
    if a.variants:variants()
    if a.band_stability:band_stability()
    if a.provenance:provenance()


if __name__=='__main__':main()
