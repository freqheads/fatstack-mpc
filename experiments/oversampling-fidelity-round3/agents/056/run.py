from pathlib import Path
import subprocess,json,sys,hashlib
import numpy as np
P=Path(__file__).resolve().parent;W=Path('/private/tmp/fatstack-r3-056');root=P.parents[3]
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
base=json.load(open(P.parent/'054/result.json'))['commands'][0];commands=[];rows=[];hashes={}
for name,source,adaptive in [('balanced',None,True),('guardeddefault',None,False),('released','/private/tmp/fatstack-1.3.0/Fatstack/src/Fatstack.cpp',False),('released_binary',None,False)]:
 cmd=[str(P/'probe.cpp') if x.endswith('/054/probe.cpp') else str(W/name) if x=='/private/tmp/fatstack-r3-054/probe' else x for x in base]
 if not adaptive:cmd=[x for x in cmd if x not in ['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']]
 if name=='released_binary':cmd.insert(1,'-DRELEASEDBIN056=1')
 if source:cmd.insert(1,'-DSOURCE056="'+source+'"')
 commands.append(cmd);c=subprocess.run(cmd,capture_output=True,text=True);(W/(name+'.build.log')).write_text(c.stdout+c.stderr)
 if c.returncode:rows.append(dict(variant=name,build_failure=c.stderr));continue
 hashes[str(W/name)]=sha256(W/name)
 for mode in ([-1,0,3] if adaptive else [0]):
  for profile in [0,1]:
   for life in ([0,1,2,3] if adaptive else [0]):
    ref=None;oref=None
    for part in [1,37]:
     out=W/f'{name}-{mode}-{profile}-{life}-{part}.f32';c=[str(W/name),str(part),str(profile),'44100',str(out),str(life),str(mode)];commands.append(c);subprocess.run(c,check=True,capture_output=True)
     raw=np.fromfile(out,dtype='f4').reshape(2,8192,2);a=raw[1];obs=np.fromfile(str(out)+'.obs',dtype='f8');obs=obs.reshape(-1,4)
     if ref is None:ref=a;oref=obs
     bad=np.argwhere(a.view('u4')!=ref.view('u4'));ob=np.argwhere(obs.view('u8')!=oref.view('u8'))
     rows.append(dict(variant=name,mode=mode,profile=profile,lifecycle=life,partition=part,input_sha256=hashlib.sha256(raw[0].tobytes()).hexdigest(),output_sha256=hashlib.sha256(a.tobytes()).hexdigest(),first_mismatch=bad[0].tolist() if len(bad) else None,unequal_words=len(bad),peak=float(np.max(np.abs(a.astype(float)-ref))),observer_first_mismatch=ob[0].tolist() if len(ob) else None,observer_unequal_words=len(ob),raw_path=str(out),raw_sha256=sha256(out),observer_sha256=sha256(Path(str(out)+'.obs'))))
for p in [P/'probe.cpp',P/'run.py',P.parent/'054/result.json',* (W/'src').glob('*'),*Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include').rglob('*.hpp')]:
 if p.is_file():hashes[str(p)]=sha256(p)
for x in base:
 p=Path(x)
 if p.is_file() and p.suffix=='.o':hashes[str(p)]=sha256(p)
write_json(P/'result.json',dict(worker_id='056',question='Localize actual 054 44.1k partition failure with lifecycle and core observer controls',kind='causal_diagnostic',status='complete_with_retained_failures',method={'input_events':'verbatim 054 formula and event calendar; forced mode only changes cap values','partitions':[1,37],'rate':44100,'lifecycles':{'0':'fresh no-op sample-rate setter','1':'48000 prepare then 44100 setter','2':'prepare then mains off/on','3':'prepare then no-op 44100 setter'},'observer_columns':['pre-limiter left','pre-limiter right','knee','output gain'],'fit':'none'},commands=commands,hashes=hashes,scalar_metrics=rows,full_failures=[r for r in rows if r.get('unequal_words',0) or 'build_failure' in r],limitations=['No CPU timing, hardware, listening, quality oracle or production changes.','Observer first divergence separates upstream core from downstream island but does not alone identify the upstream node.'],artifacts={'runnable':str(P/'run.py'),'private_tree':str(W/'src')}))
for r in rows:
 if r.get('partition')==37 or 'build_failure' in r:print(json.dumps(r))
subprocess.run([sys.executable,str(P/'analyze.py')],check=True)
