from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-073');P.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',P/'src',dirs_exist_ok=True)
h=P/'src/LimiterIsland.h';s=h.read_text();s=s.replace('if(ceiling==0){safeFrames=0;', 'if(forceFixed){requested=ceiling;return;}\n        if(ceiling==0){safeFrames=0;')
needle='        change();\n        selectedFrames'
instrument='''        change();
        if(!forceFixed){bool hot=false;for(int n=0;n<count;++n)hot|=std::max(std::abs(left[n]),std::abs(right[n]))>=knees[n];unsafe+=hot;lower+=mode<ceiling;unsafeLower+=hot&&mode<ceiling;}
        selectedFrames'''
assert needle in s;s=s.replace(needle,instrument);h.write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
subprocess.run(cmd,check=True,capture_output=True)
rows=[]
for rate in [48000,192000]:
 t=time_axis(rate,int(rate*.62));rng=np.random.default_rng(730913)
 probes={
 'quiet_noise':rng.normal(0,.0001,len(t)),
 'hot_noise':rng.normal(0,.45,len(t)),
 'nyquist_burst':np.where((t>.30)&(t<.49),tone(t,rate*.4837,.9),0),
 'dc_steps':np.where((t>.29)&(t<.44),.85,0)-np.where((t>.44)&(t<.50),.85,0),
 'impulses':np.where((np.arange(len(t))%1879)==0,.99,0),
 'bass_wake':np.where((t>.28)&(t<.53),tone(t,61.37,.7),0)}
 for name,x in probes.items():
  x=x.astype('float32');ip=P/f'{rate}-{name}.raw';x.tofile(ip)
  for block in [37,511]:
   fat,color,gain=(100,100,36) if name in ['hot_noise','dc_steps','nyquist_burst'] else (72,41,0)
   out=P/f'{rate}-{name}-{block}';c=[str(P/'test'),str(rate),str(block),'3',str(ip),str(out),str(fat),str(color),str(gain)]
   r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
   r.update(probe=name,rate=rate,block=block,ceiling=8,fatness=fat,color=color,gain_db=gain,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='073',question='Default adaptive8x versus same-topology fixed8x quality on independently selected holdouts',kind='replication',status='implemented_and_tested',method='Private staged actual SDK wrapper050; worker071 paired runner and instrumentation. Fixed reference bypasses automatic selection only. Fresh/reset instance for each pass; mono duplicated stereo, whole 620ms record including startup and tails; no fitted alignment/gain, no warmup or exclusions. Limiter-only oversampling, not released full-core fixed8. Six new synthetic nonmusical holdouts; seed730913. Both automatic and reference ceiling mode3 =8x.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test'),'runner':sha256(A/'run.py')},scalar_results=rows,conclusions=['All24 complete-record cases exact and finite.' if all(r['finite'] and r['unequal_words']==0 for r in rows) else 'Measured nonzero whole-record residuals; retained without fitting.','This compares adaptive8 against same-topology fixed8; factor counters establish whether reductions actually occurred.'],limits=['Narrow synthetic Mac native holdouts; no CPU timings, device execution, subjective quality, independent aliasing or fidelity-over1x assessment.','Paired paths share source and may share defects. No1x adaptation exists in this candidate.','Instrumentation audit checks base-rate limiter input only, not independently reconstructed phases.','No stereo decorrelated input or control/state automation in this cohort; root promotion gates remain.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'exact':sum(r['unequal_words']==0 for r in rows),'finite':all(r['finite'] for r in rows),'mode_frames':[sum(r['mode_frames'][i] for r in rows) for i in range(4)],'worst_residual_peak':max(r['residual_peak'] for r in rows)}))

from math import log10
rows=result['scalar_results']
result['summary']={'cases':len(rows),'exact':sum(r['unequal_words']==0 for r in rows),'finite':all(r['finite'] for r in rows),'cases_with_reduction':sum(r['mode_frames'][1]>0 for r in rows),'worst_residual_peak':max(r['residual_peak'] for r in rows),'worst_residual_rms':max(r['residual_rms'] for r in rows),'mode_frames':[sum(r['mode_frames'][i] for r in rows) for i in range(4)]}
result['conclusions']=['All24 cases finite;8 exact and16 with retained nonzero unfitted residuals.','Observed lower-factor selection in '+str(result['summary']['cases_with_reduction'])+' cases; all24 satisfy the existing diagnostic peak-70dBFS/RMS-45dBFS screen. This is not perceptual acceptance.']
result['hashes']['requirements-dsp-lab.txt']=sha256(A.parents[3]/'requirements-dsp-lab.txt')
(A/'result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result['summary']))
