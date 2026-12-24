from pathlib import Path
import subprocess,json,hashlib,numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-042');P.mkdir(exist_ok=True);commands=[];rows=[]
for shadow in (False,True):
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),*(['-DFATSTACK_ISLAND_SHADOW=1'] if shadow else []),str(A/'test.cpp'),'-o',str(P/('shadow' if shadow else 'replay'))];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
for seed in (42001,42002):
 for cap in (2,3):
  for offset in (0,1,37,255,510,511,512,600):
   n=12000+offset+37+1024
   x=signals.stereo(signals.normal_noise(.8,n,seed=seed),signals.normal_noise(.5,n,seed=seed+100)).astype('<f4');payload=x.tobytes();outs=[];stats=[]
   for name in ('replay','shadow'):
    q=subprocess.run([str(P/name),str(cap),str(offset)],input=payload,capture_output=True,check=True);outs.append(np.frombuffer(q.stdout,'<f4'));stats.append(json.loads(q.stderr));(P/f'{seed}-{cap}-{offset}-{name}.f32').write_bytes(q.stdout)
   live=offset<511
   row=dict(seed=seed,ceiling_factor=2**cap,offset_after_first_fade_frame=offset,expected_live=live,words=len(outs[0]),unequal=int(np.count_nonzero(outs[0].view('u4')!=outs[1].view('u4'))),max_error=float(np.max(np.abs(outs[0]-outs[1]))),finite=bool(np.isfinite(outs).all()),replay=stats[0],shadow=stats[1],input_sha256=hashlib.sha256(payload).hexdigest())
   row['restoration_pass']=stats[0]['replay_delta']==(0 if live else 64) and stats[1]['replay_delta']==0
   rows.append(row)
passed=all(r['unequal']==0 and r['finite'] and r['restoration_pass'] for r in rows)
write_json(A/'result.json',dict(worker_id='042',question='Upward safety requests during lower fades: live restoration versus expired-fade replay',kind='experiment',status='measured',passed=passed,method='Actual003 ceiling scalar class compiled replay and continuous-shadow variants. Certified quiet history starts a512-frame downfade; nonlinear37-frame onset arrives at eight offsets across and after fade. Complete startup/onset/tail stereo records compared bitwise without fitting or exclusions.',commands=commands+[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],hashes={str(f):sha256(f) for f in [A/'test.cpp',A/'run.py',Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h'),Path('/private/tmp/fatstack-swarm-003/DynamicsMath.h'),P/'replay',P/'shadow']},cases=rows,summary=dict(cases=len(rows),words=sum(r['words'] for r in rows),unequal=sum(r['unequal'] for r in rows),restoration_failures=sum(not r['restoration_pass'] for r in rows)),conclusions=['Live upper branch is restored without replay before fade expiry; expired upper branch reconstructs64 prior frames. Both are bit-exact to continuous shadows in tested complete records.' if passed else 'Restoration or exactness falsified; inspect retained cases.'],limits=['Scalar003 prototype; no actual SDK wrapper integration','48kHz only,4x/8x ceilings and finite seeded synthetic cohort','No CPU timing, device execution, listening, or quality-over1x claim','Engineering exactness policy only; not perceptual acceptance'],raw_records=str(P/'*.f32')))
print(json.dumps(dict(passed=passed,cases=len(rows),unequal=sum(r['unequal'] for r in rows),restoration_failures=sum(not r['restoration_pass'] for r in rows))))
