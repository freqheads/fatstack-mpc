from pathlib import Path
import sys,json,shutil,subprocess,difflib,datetime
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[3];W=Path('/private/tmp/fatstack-r4-063');BASE=Path('/private/tmp/fatstack-r3-post-balanced')
plan=dict(worker='063',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),question='Independently reproduce and localize inherited44.1k HP startup partition witness',rates=[44100,48000],blocks=[1,37,128,511],profiles=[0,1],lifecycles={'0':'fresh initial setter','3':'prepare then no-op same-rate setter diagnostic'},modes=['default','adaptive'],selected_factor='1x mode0 for both; excludes active oversampling',policies=['off','sdkdefault'],input='verbatim previous056/probe.cpp dense and sparse profiles,8192frames,25Color events',scores='complete original stereo Float words,RMS/peak,no fit/trim/normalization; stage traces diagnostic only',preservation='Each instrumented output must equal same-policy001 actual compiled control library via same probe host',limits='Not new holdout/fidelity/CPU; diagnostic lifecycle changes startup and is not a fix')
write_json(A/'PLAN.json',plan)
shutil.copytree(BASE/'src',W/'src',dirs_exist_ok=False);shutil.copytree(BASE/'dsp-lab',W/'dsp-lab',dirs_exist_ok=False)
f=W/'src/FatstackCore.h';before=f.read_text();after=before.replace('                idleGates[stage].end(a[0],a[1],b[0],b[1],count,sampleRate);','                record056stage(stage,b[0],b[1],awake,count);\n                idleGates[stage].end(a[0],a[1],b[0],b[1],count,sampleRate);')
assert after!=before;f.write_text(after)
(A/'instrumentation.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/FatstackCore.h',tofile='b/FatstackCore.h')))
s=(R/'experiments/oversampling-fidelity-round3/agents/056/probe.cpp').read_text().replace('/private/tmp/fatstack-r3-056/src/Fatstack.cpp',str(W/'src/Fatstack.cpp')).replace('dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW)','dlopen(argv[7],RTLD_NOW)')
(A/'probe.cpp').write_text(s)
base=json.loads((R/'experiments/oversampling-fidelity-round3/agents/054/result.json').read_text())['commands'][0]
base=[x.replace('/private/tmp/fatstack-r3-balanced/dsp-lab',str(W/'dsp-lab')) for x in base]
base=[x for x in base if x not in ['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1','-ffp-contract=off','-fno-fast-math']]
base=[str(A/'probe.cpp') if x.endswith('/054/probe.cpp') else x for x in base]
commands=[];libs={};builds=[]
for policy,mode in [(p,m) for p in ['off','sdkdefault'] for m in ['default','adaptive']]+[('off','control')]:
 cmd=list(base);out=W/(policy+'-'+mode);cmd[cmd.index('-o')+1]=str(out)
 if policy=='off':cmd[1:1]=['-ffp-contract=off','-fno-fast-math']
 if mode=='adaptive':cmd[1:1]=['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
 if mode=='control':cmd.insert(1,'-DRELEASEDBIN056=1')
 libs[policy,mode]=out;commands.append(cmd)
lockfiles=[A/'run.py',A/'PLAN.json',A/'probe.cpp',A/'instrumentation.patch',* (W/'src').glob('*'),* (W/'dsp-lab/src/dsp_lab/include').rglob('*.hpp')]
write_json(A/'LOCK.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p):sha256(p) for p in lockfiles if p.is_file()},commands=commands))
for cmd in commands:
 c=subprocess.run(cmd,capture_output=True,text=True);builds.append(dict(command=cmd,returncode=c.returncode,stderr=c.stderr))
 if c.returncode:write_json(A/'build-failure.json',builds);raise RuntimeError(c.stderr)
rows=[];partition=[];preservation=[]
def run(exe,part,profile,rate,life,raw,control=None):
 cmd=[str(exe),str(part),str(profile),str(rate),str(raw),str(life),'0']+([str(control)] if control else [])
 c=subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd)
 a=np.fromfile(raw,dtype='f4').reshape(2,8192,2);tr=[]
 for stage in range(3):tr.append(np.fromfile(str(raw)+'.stage'+str(stage),dtype='f8').reshape(-1,3))
 return a,tr
for policy in ['off','sdkdefault']:
 for mode in ['default','adaptive']:
  control=Path('/private/tmp/fatstack-r4-001')/policy/(mode+'.dylib')
  for rate in [44100,48000]:
   for profile in [0,1]:
    for life in [0,3]:
     ref=None;tsref=None
     for block in [1,37,128,511]:
      with audio_workspace() as tmp:
       data,ts=run(libs[policy,mode],block,profile,rate,life,tmp/'instrumented.f32')
       ct,_=run(libs['off','control'],block,profile,rate,life,tmp/'control.f32',control)
       x,y=data;exact=bool(np.array_equal(y.view('u4'),ct[1].view('u4')))
       preservation.append(dict(policy=policy,mode=mode,rate=rate,profile=profile,life=life,block=block,exact=exact))
       if ref is None:ref=y.copy();tsref=[v.copy() for v in ts]
       d=y.astype(float)-ref.astype(float);bad=np.argwhere(y.view('u4')!=ref.view('u4'))
       stages=[]
       for k,(a,b) in enumerate(zip(tsref,ts)):
        sbad=np.argwhere(a.view('u8')!=b.view('u8'))
        stages.append(dict(stage=k,first_mismatch=sbad[0].tolist() if len(sbad) else None,unequal_words=len(sbad),first_frame_reference=a[0].tolist(),first_frame_current=b[0].tolist(),trace_sha256=__import__('hashlib').sha256(b.tobytes()).hexdigest()))
       rows.append(dict(policy=policy,mode=mode,rate=rate,profile=profile,life=life,block=block,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),output_sha256=__import__('hashlib').sha256(y.tobytes()).hexdigest(),finite=bool(np.isfinite(y).all()),first_mismatch=bad[0].tolist() if len(bad) else None,unequal_words=len(bad),rms=float(np.sqrt(np.mean(d*d))),peak=float(np.max(abs(d))),stages=stages))
result=dict(worker_id='063',status='complete',plan=plan,builds=builds,commands=commands,rows=rows,preservation=preservation,summary=dict(records=len(rows),same_policy_instrumentation_exact=sum(x['exact'] for x in preservation),same_policy_comparisons=len(preservation),partition_failures=sum(x['unequal_words']>0 for x in rows)),limits=['Selected1x only; this localizes pre-island upstream path, not all oversampled rates.','No timing, listening, MPC, ARM or production fix.','Lifecycle control intentionally changes startup behavior.','Source hooks record existing values and activity; stage records diagnose only after complete-output preservation.','Prior report fixtures reused as regressions, not fresh holdout.'],hashes={str(p):sha256(p) for p in [A/'run.py',A/'probe.cpp',A/'PLAN.json',A/'LOCK.json',A/'instrumentation.patch',*libs.values()]})
write_json(A/'result.json',result)
print(json.dumps(result['summary']))
