"""Fatstack-specific physical-clock reference falsification; no timing or retained audio."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,shutil,difflib,datetime,hashlib,subprocess
import numpy as np
from scipy.signal import firwin,resample_poly
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
A=Path(__file__).resolve().parent; R=A.parents[3]; P=Path('/private/tmp/fatstack-r4-044/retry');B=Path('/private/tmp/fatstack-r3-post-balanced')
assert not P.exists(),'fresh stage required';P.mkdir();shutil.copytree(B/'src',P/'src');shutil.copytree(B/'dsp-lab',P/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__','*.egg-info'))
patch=[]
def change(name,fun):
 p=P/'src'/name;old=p.read_text();new=fun(old);assert new!=old,name;p.write_text(new);patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
change('Fatstack.cpp',lambda s:s.replace('std::clamp(rate, 8000.0, 384000.0)','std::max(rate, 8000.0)'))
change('HighpassControl.h',lambda s:s.replace('return fatstackMath::exp2(exponent);','const float anchor = fatstackMath::exp2((fatstackMath::log2(nominal) * 44100.f) / 48000.f);\n    return float(std::pow(double(anchor),48000.0/sampleRate));'))
def core(s):
 s=s.replace('void refresh(const std::array<double,5>& values,bool activation)', 'void refresh(const std::array<double,5>& values,bool activation,int physicalPeriod=32)')
 s=s.replace('ramp.refresh(target,32);','ramp.refresh(target,physicalPeriod);')
 s=s.replace('for (int offset=0;offset<context.numFrames;offset+=64) {','const int referenceRatio=std::max(1,int(std::llround(sampleRate/48000.0)));\n        const int referenceChunk=64*referenceRatio,referencePeriod=32*referenceRatio;\n        for (int offset=0;offset<context.numFrames;offset+=referenceChunk) {')
 s=s.replace('std::min(64,context.numFrames-offset)','std::min(referenceChunk,context.numFrames-offset)').replace('[64]','[2048]')
 s=s.replace('(colorFrames&31u)==0','colorFrames%std::uint64_t(referencePeriod)==0').replace('t.a1,t.a2},first);','t.a1,t.a2},first,referencePeriod);')
 s=s.replace('hpBiasRemaining[stage]=32;','hpBiasRemaining[stage]=referencePeriod;')
 s=s.replace('fatstackDynamics::envelope(envelope,level)','dsp_lab::runtime::smooth<double,dsp_lab::runtime::SmoothingForm::fusedDecay>(envelope,double(fatstackDynamics::finiteSample(level)),std::pow(fatstackDynamics::decay(double(level)>envelope),48000.0/sampleRate))')
 return s
change('FatstackCore.h',core);(A/'reference.patch').write_text(''.join(patch))
old=json.loads((R/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());original=next(c for c in old['commands'] if '-dynamiclib'in c and Path(c[-1]).name=='default.dylib')
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Test full compiled physically retimed reference convergence, not only clipper.',valid_domain='48k base, integer8/16 expansion, internal factor1, native48k retained compressor/HP decay anchor; Color/HP bias32base periods and64base chunk count scaled. Float control states retained intentionally; not a Double oracle.',cases=['held','automation'],base_frames=40800,base_rate=48000,factors=[8,16],block_base=128,policies=['off','sdkdefault'],controls=[90,70,6],events='Historical actual host applies Fatness90 Color95 Gain12 before sample .75*rate, split callbacks exactly. Output/Mix/AutoGain host defaults unchanged.',signal='Globalphase0 sin997*.5 +sin10501*.24 stereo right−.61, startup0.025s, activeuntil0.79s, injected impulses2048:2052 +.7, complete tail.',resampling='Blackman firwin128*f+1 cutoff.98/f; centered SciPy resample_poly; inputFloat32/outputFloat32. No fit, normalization or trimming; raw and separate analytical32base zero-padding retained as scalar scores.',gate='Existing complete-record score engineering gates RMS−70/peak−45/worst10ms−55/SNR60; no hearing threshold.',limits=['Native48k anchor differs from nominal continuous-time design.','Float control smoothing and coefficient rounding may prevent convergence.','44.1k constructor HP startup remains outside valid domain.','State topology and fastapprox remain shared, so even convergence is not independent ideal truth.'])
write_json(A/'PLAN.json',plan)
write_json(A/'LOCK.json',dict(plan_sha256=sha256(A/'PLAN.json'),script=sha256(A/'run.py'),source={str(p.relative_to(P)):sha256(p)for p in sorted((P/'src').glob('*'))if p.is_file()},patch=sha256(A/'reference.patch'),host=sha256(Path('/private/tmp/fatstack-stable-island-final/host')),object_hashes={v:sha256(Path(v))for v in original if v.endswith('.o')}))
result=dict(status='running',commands=[],cases=[],plan=plan,lock=sha256(A/'LOCK.json'),toolchain=toolchain(),source_policy='Private actual corrected source copy only; no generic mechanism introduced, shared runtime smooth and installed signals/provenance/metrics/workspaces reused.')
try:
 for policy in plan['policies']:
  cmd=[v.replace(str(B),str(P))for v in original];cmd[cmd.index('-o')+1]=str(P/(policy+'.dylib'))
  if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
  q=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append(dict(argv=cmd,returncode=q.returncode,stderr=q.stderr));assert q.returncode==0,q.stderr
 sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
 t=signals.time_axis(48000,40800);z=(signals.tone(t,997,.5)+signals.tone(t,10501,.24))*((t>.025)&(t<.79));z[2048:2052]+=.7;x=signals.stereo(z,-.61*z).astype('<f4');result['input_sha256']=hashlib.sha256(x.tobytes()).hexdigest()
 for policy in plan['policies']:
  args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=P/(policy+'.dylib'))
  for events in [False,True]:
   outputs={};raw={};hashes={}
   for f in [8,16]:
    taps=firwin(128*f+1,.98/f,window='blackman');hi=resample_poly(x,f,1,axis=0,window=taps).astype('<f4')
    cmd=study.command(args,'render',48000*f,128*f,[90,70,6],'1x',events,len(hi));result['commands'].append(dict(argv=cmd))
    y,trace=study.render(args,hi,48000*f,128*f,[90,70,6],'1x',events)
    raw[f]=resample_poly(y,1,f,axis=0,window=taps).astype('<f4')
    outputs[f]=resample_poly(np.pad(y,((32*f-32,32),(0,0))),1,f,axis=0,window=taps).astype('<f4')
    hashes[str(f)]=dict(input=hashlib.sha256(hi.tobytes()).hexdigest(),high=hashlib.sha256(y.tobytes()).hexdigest(),raw=hashlib.sha256(raw[f].tobytes()).hexdigest(),analytical=hashlib.sha256(outputs[f].tobytes()).hexdigest(),trace=trace)
    del hi,y
   result['cases'].append(dict(policy=policy,events=events,raw=study.score(raw[8],raw[16],48000),analytical32base=study.score(outputs[8],outputs[16],48000),hashes=hashes))
   del outputs,raw
 result['status']='complete_reference_unqualified';result['summary']=dict(cases=len(result['cases']),analytical_passes=sum(c['analytical32base']['screen_pass'] for c in result['cases']),raw_passes=sum(c['raw']['screen_pass'] for c in result['cases']))
 result['libraries']={p:dict(path=str(P/(p+'.dylib')),sha256=sha256(P/(p+'.dylib')))for p in plan['policies']}
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'result.json',result)
print(result['summary'])
for row in result['cases']:print(row['policy'],row['events'],row['analytical32base']['residual_rms_dbfs'],row['analytical32base']['residual_peak_dbfs'])
