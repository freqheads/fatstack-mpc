"""Fatstack-specific automatic oversampling policy screen; no plugin installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import numpy as np
from scipy.signal import butter, sosfilt
from dsp_lab import signals
from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms, db
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.waveform import compare
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
POLICIES={'1x':0,'2x':1,'4x':2,'8x':3,'color':4,'spectral':5,'combined':6,'switch_8_to_4':7,'switch_4_to_8':8}

def fixture(name,rate,seconds,*,holdout=False):
    n=round(rate*seconds);t=signals.time_axis(rate,n)
    fscale=1.137 if holdout else 1.
    if name=='bass_sine': x=signals.tone(t,83*fscale,.5)
    elif name=='mid_sine': x=signals.tone(t,997*fscale,.5)
    elif name=='high_sine': x=signals.tone(t,9973*fscale,.5)
    elif name=='two_tone': x=signals.tone(t,707*fscale,.25)+signals.tone(t,10501*fscale,.25)
    elif name=='low_noise': x=sosfilt(butter(4,1800,fs=rate,output='sos'),signals.normal_noise(.35,n,seed=517 if holdout else 42))
    elif name=='wide_noise': x=signals.normal_noise(.15,n,seed=731 if holdout else 43)
    elif name=='log_sweep': x=signals.log_sweep(t,45*fscale,min(20000,rate*.44),.5)
    elif name=='transient_train':
        noise=signals.normal_noise(.2,n,seed=94 if holdout else 44)
        phase=np.remainder(t,.31 if holdout else .4)
        x=(noise+signals.tone(t,91*fscale,.6))*np.exp(-phase/.025)
    else: raise ValueError(name)
    # Preserve startup and release; diagnose asymmetric stereo without mono cancellation.
    x=np.asarray(x);x[t<.04]=0;x[t>seconds-.12]=0
    if holdout:
        x*=signals.level_window(t,start=.52,end=.95,inside=1.7,outside=.25)
        return signals.stereo(x,-x*.37)
    return signals.stereo(x,x*.79)

def command(args,task,rate,block,controls,policy,events,frames,iterations=1):
    return [str(args.output/'host'),task,str(args.plugin),str(rate),str(block),*[str(v) for v in controls],str(POLICIES[policy]),str(int(events)),str(frames),str(iterations)]

def render(args,x,rate,block,controls,policy,events=False):
    with audio_workspace() as scratch:
        trace=scratch/'selection.json'
        y=render_float32(command(args,'render',rate,block,controls,policy,events,len(x))+[str(trace)],x)
        return y,json.loads(trace.read_text())

def score(y,z,rate):
    # Whole-record original Float outputs are primary. No fitting or trimming.
    m=compare(y,z,rate)
    residual=z.astype(float)-y.astype(float)
    width=max(1,round(rate*.01));worst=max(rms(residual[i:i+width]) for i in range(0,len(y),width))
    m['residual_peak_dbfs']=db(float(np.abs(residual).max()))
    m['worst_10ms_residual_rms_dbfs']=db(worst)
    m['unequal_float_words']=int(np.count_nonzero(y.view(np.uint32)!=z.view(np.uint32)))
    m['float_words']=int(y.size)
    m['screen_pass']=bool(m['residual_rms_dbfs']<=-70 and m['residual_peak_dbfs']<=-45 and m['worst_10ms_residual_rms_dbfs']<=-55 and (m['reference']['rms_dbfs']<=-80 or m['snr_db'] is not None and m['snr_db']>=60))
    return m

def build(args):
    flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(args.sdk/'framework'),'-I'+str(get_include())]
    cmd=['clang++',*flags,str(HERE/'host.cpp'),'-o',str(args.output/'host')]
    subprocess.run(cmd,check=True)
    record={'plan_sha256':sha256(HERE/'PLAN.json'),'recipe_sha256':sha256(Path(__file__)),'host_source_sha256':sha256(HERE/'host.cpp'),'host_binary_sha256':sha256(args.output/'host'),'plugin_sha256':sha256(args.plugin),'plugin_path':str(args.plugin),'build_command':cmd,'dsp_lab':toolchain(),'platform':platform.platform(),'machine':platform.machine(),'compiler':subprocess.check_output(['clang++','--version'],text=True),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
    write_json(args.output/'build.json',record)

def quality(args):
    plan=json.loads((HERE/'PLAN.json').read_text());rows=[]
    for rate in plan['screen_rates']:
        for name in plan['probes']:
            x=fixture(name,rate,plan['probe_seconds'])
            source_hash=hashlib.sha256(x.tobytes()).hexdigest()
            for controls in plan['controls_fatness_color_gain_db']:
                reference,trace=render(args,x,rate,128,controls,'8x')
                for policy in ('1x','2x','4x','color','spectral','combined'):
                    y,selection=render(args,x,rate,128,controls,policy)
                    rows.append({'panel':'screen','probe':name,'rate':rate,'block':128,'controls':controls,'policy':policy,'source_sha256':source_hash,'reference_sha256':hashlib.sha256(reference.tobytes()).hexdigest(),'candidate_sha256':hashlib.sha256(y.tobytes()).hexdigest(),'selection':selection,'metrics':score(reference,y,rate)})
                print('screen',rate,name,controls,flush=True)
                write_json(args.output/'quality.json',{'status':'running','cases':rows})
    # Policies are frozen before screening; this panel is never used for tuning.
    for rate in plan['screen_rates']:
        for block in (37,511):
            for name in ('bass_sine','high_sine','wide_noise','transient_train'):
                x=fixture(name,rate,plan['probe_seconds'],holdout=True);controls=[40,25,-3]
                reference,_=render(args,x,rate,block,controls,'8x',True)
                for policy in ('2x','4x','color','spectral','combined'):
                    y,selection=render(args,x,rate,block,controls,policy,True)
                    rows.append({'panel':'holdout','probe':name,'rate':rate,'block':block,'controls':controls,'control_event':'at .75s Fatness90 Color95 Gain+12dB','policy':policy,'source_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'selection':selection,'metrics':score(reference,y,rate)})
    # Isolate the released engine-reset/crossfade behavior, regardless of detector.
    for policy in ('switch_8_to_4','switch_4_to_8'):
        x=fixture('mid_sine',48000,1.5);controls=[65,60,0]
        reference,_=render(args,x,48000,128,controls,'8x')
        y,selection=render(args,x,48000,128,controls,policy)
        rows.append({'panel':'forced_transition','probe':'mid_sine','rate':48000,'block':128,'controls':controls,'policy':policy,'selection':selection,'metrics':score(reference,y,48000)})
    summary={}
    for panel in ('screen','holdout','forced_transition'):
        summary[panel]={}
        for policy in POLICIES:
            selected=[r for r in rows if r['panel']==panel and r['policy']==policy]
            if not selected:continue
            summary[panel][policy]={'cases':len(selected),'passes':sum(r['metrics']['screen_pass'] for r in selected),'worst_residual_rms_dbfs':max(r['metrics']['residual_rms_dbfs'] for r in selected),'worst_residual_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in selected)}
    write_json(args.output/'quality.json',{'status':'complete','screen_is_not_audibility':True,'summary':summary,'cases':rows})
    print(json.dumps(summary,indent=2),flush=True)

def cpu(args):
    rows=[]
    # Serial AB/BA pairs, all builds/quality work completed before this function.
    for name,controls in [('bass_sine',[30,20,-6]),('mid_sine',[65,60,0]),('wide_noise',[30,20,-6]),('transient_train',[65,60,0])]:
        rate=48000;block=128;x=fixture(name,rate,1.5)
        for candidate in ('2x','4x','color','spectral','combined'):
            pairs=[]
            for order in paired_order(4):
                runs={}
                for label in order:
                    policy='8x' if label=='reference' else candidate
                    cmd=command(args,'benchmark',rate,block,controls,policy,False,len(x),2048)
                    p=subprocess.run(cmd,input=x.astype('<f4').tobytes(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
                    runs[label]=json.loads(p.stdout)
                pairs.append({**runs,'order':list(order),'probe':name,'rate':rate,'block':block,'policy':candidate})
            rows.append({'probe':name,'controls':controls,'policy':candidate,'paired':summarize_pairs(pairs)})
            write_json(args.output/'cpu.json',{'status':'running','native_only':True,'cases':rows})
            print('cpu',name,candidate,rows[-1]['paired']['statistics']['cpu'],flush=True)
    write_json(args.output/'cpu.json',{'status':'complete','native_only':True,'cases':rows})

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--sdk',type=Path,required=True);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--phase',choices=('build','quality','cpu'),required=True)
    a=p.parse_args();a.sdk=a.sdk.resolve();a.plugin=a.plugin.resolve();a.output=a.output.resolve();a.output.mkdir(exist_ok=True,parents=True)
    {'build':build,'quality':quality,'cpu':cpu}[a.phase](a)
