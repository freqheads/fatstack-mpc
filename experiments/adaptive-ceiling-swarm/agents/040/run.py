from pathlib import Path
import subprocess,json,numpy as np,hashlib
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
r=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-040');p.mkdir(exist_ok=True);base=Path('/private/tmp/fatstack-swarm-003');commands=[]
for shadow in (False,True):
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),*(['-DFATSTACK_ISLAND_SHADOW=1'] if shadow else []),str(r/'scalar.cpp'),'-o',str(p/('shadow' if shadow else 'replay'))];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
rows=[];blocks=16384;n=sum((1,37,64)[b%3] for b in range(blocks));phases=[];pos=0
for b in range(blocks):
 phases.append(pos%128);pos+=(1,37,64)[b%3]
for seed in (40001,40002,40003):
 x=signals.stereo(signals.normal_noise(.8,n,seed=seed),signals.normal_noise(.31,n,seed=seed+100)).astype('<f4');x[n//4:n//2]*=.00001;x[3*n//4:7*n//8]=0
 # Isolated wake impulses around128-frame ring boundaries exercise prior metadata.
 for q in (127,128,129,32767,32768,32769,n-129,n-128):x[q]=(.97,-.81)
 outs=[];counts=[]
 for v in ('replay','shadow'):
  q=subprocess.run([str(p/v),str(blocks)],input=x.tobytes(),capture_output=True,check=True);outs.append(np.frombuffer(q.stdout,dtype='<f4'));counts.append(q.stderr.decode().strip())
 rows.append(dict(seed=seed,frames=n,ring_wraps=n//128,callback_start_ring_phases=len(set(phases)),words=len(outs[0]),unequal=int(np.count_nonzero(outs[0].view('u4')!=outs[1].view('u4'))),max_abs_error=float(np.max(np.abs(outs[0]-outs[1]))),finite=bool(np.isfinite(outs).all()),switches_replay_frames_upshifts=counts,input_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
passed=all(z['unequal']==0 and z['finite'] for z in rows)
write_json(r/'result.json',dict(worker_id='040',question='128-ring wrap and longrun stale metadata/history hazards',kind='replication',status='measured',passed=passed,method='003 scalar ceiling candidate replay versus continuous shadows, 16384 captures per seed with1/37/64 internal chunks, absolute-frame-varying knee/gain, post/activity flags, long quiet/silence and boundary impulses. Whole-record unfitted Float-word comparisons.',commands=commands+[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(r/'run.py')]],hashes={str(f):sha256(f) for f in [r/'scalar.cpp',r/'run.py',base/'LimiterIsland.h',base/'DynamicsMath.h',p/'replay',p/'shadow']},cases=rows,summary=dict(cases=len(rows),words=sum(z['words'] for z in rows),unequal=sum(z['unequal'] for z in rows),ring_wraps=sum(z['ring_wraps'] for z in rows)),conclusions=['No stale-history/metadata mismatch in tested ring wraps' if passed else 'Replay mismatch observed'],limits=['Finite synthetic scalar replay replication; not full-engine fidelity, CPU, listening or hardware acceptance','48kHz and scalar FIR backend only; no uint64 cursor overflow or concurrent access tested','003 prerequisite headers must remain available for reproduction','No state/rate/capacity changes in this bounded cohort; previous038 current-wrapper tests cover separate events']))
print(json.dumps(dict(passed=passed,cases=len(rows),frames_each=n,ring_phases=len(set(phases)),words=sum(z['words'] for z in rows),unequal=sum(z['unequal'] for z in rows))))
