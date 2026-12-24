from pathlib import Path
import json,subprocess,numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');a=r/'experiments/adaptive-ceiling-swarm/agents/038';p=Path('/private/tmp/fatstack-swarm-038');base=Path('/private/tmp/fatstack-stable-island-final')
rows=[];commands=[]
for shadow in (False,True):
 out=p/('shadow' if shadow else 'replay');cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),*(['-DFATSTACK_ISLAND_SHADOW=1'] if shadow else []),str(a/'scalar.cpp'),'-o',str(out)];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
for seed in (38001,38002,38003):
 n=sum(1 if b%3==0 else 37 if b%3==1 else 64 for b in range(1024));x=signals.stereo(signals.normal_noise(.8,n,seed=seed),signals.normal_noise(.31,n,seed=seed+100)).astype('<f4');x[5000:12000]*=.0001;x[18000:21000]=0
 outputs=[];counts=[]
 for v in ('replay','shadow'):
  q=subprocess.run([str(p/v)],input=x.tobytes(),capture_output=True,check=True);outputs.append(np.frombuffer(q.stdout,dtype='<f4'));counts.append(q.stderr.decode().strip())
 rows.append(dict(cohort='003_scalar_replication',seed=seed,words=len(outputs[0]),unequal=int(np.count_nonzero(outputs[0].view('u4')!=outputs[1].view('u4'))),max_error=float(np.max(np.abs(outputs[0]-outputs[1]))),finite=bool(np.isfinite(outputs).all()),switches_replay_frames_upshifts=counts,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest()))
for seed in (38101,38102):
 n=16384;x=signals.stereo(signals.normal_noise(.5,n,seed=seed),signals.normal_noise(.17,n,seed=seed+100)).astype('<f4');x[2400:4500]=0;x[9000:12000]*=.0001;x[3199,0]=np.nan;x[5907,1]=np.inf
 for auto in (False,True):
  for block in (1,37,128,511):
   for mode in (1,3):
    cmd=[str(base/'contracts'),str(base/('auto-shadow.dylib' if auto else 'shadow.dylib')),str(base/('auto.dylib' if auto else 'island.dylib')),'48000',str(block),str(mode),'1',str(n)];q=subprocess.run(cmd,input=x.tobytes(),capture_output=True);assert q.returncode!=2,q.stderr
    rows.append(dict(cohort='current_wrapper_replication',seed=seed,auto=auto,**json.loads(q.stdout),input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest()))
passed=all(z['unequal']==0 and z['finite'] for z in rows)
write_json(a/'result.json',dict(worker_id='038',question='Exact64-frame replay versus continuous shadows with new random histories',kind='replication',status='measured',passed=passed,method='003 scalar ceiling patch and current check_contracts ABI wrapper; unfitted complete records and randomized DSP Lab noise, varying knees/gain/activity, rapid ceilings and wrapper automation/reset/rate/capacity/state events. 050 wrapper reviewed for compatibility scope; its dual graph is not this binary.',commands=commands+[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(a/'run.py')]],hashes={str(f):sha256(f) for f in [a/'scalar.cpp',a/'run.py',Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h'),p/'replay',p/'shadow',base/'contracts',base/'shadow.dylib',base/'island.dylib',base/'auto-shadow.dylib',base/'auto.dylib']},cases=rows,summary=dict(cases=len(rows),words=sum(z['words'] for z in rows),unequal=sum(z['unequal'] for z in rows)),conclusions=['Exact replay preserved in this new randomized cohort' if passed else 'Exact replay falsified'],limits=['No CPU timings, hardware, listening or broad rate coverage','Scalar003 ceiling hard-handover quality not assessed','050 dual graph not independently rendered; current wrapper replication only','Finite randomized cohort does not prove all histories']))
print(json.dumps({'passed':passed,'cases':len(rows),'words':sum(z['words'] for z in rows),'unequal':sum(z['unequal'] for z in rows)}))
