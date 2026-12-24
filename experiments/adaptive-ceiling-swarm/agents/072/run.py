from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-072');P.mkdir(exist_ok=True)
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
for rate in [48000,96000]:
 t=time_axis(rate,int(rate*.82));rng=np.random.default_rng(720317)
 probes={
 'quiet_to_hot_bass':tone(t,61,np.where((t>=.34)&(t<.65),.85,.00008)),
 'quiet_to_hot_noise':rng.normal(0,1,len(t))*np.where((t>=.34)&(t<.65),.55,.00004),
 'quiet_to_nyquist':tone(t,rate*.489,np.where((t>=.34)&(t<.65),.95,.00003)),
 'quiet_to_dc_plateau':np.where(t<.34,.00005,np.where(t<.65,.9,0)),
 'quiet_to_sparse_pulses':np.where(t<.34,tone(t,193,.00005),np.where((t<.65)&((np.arange(len(t))%137)==0),.99,0)),
 'quiet_to_asymmetric_mix':np.where(t<.34,tone(t,379,.00007),np.where(t<.65,.3+tone(t,113,.5)+tone(t,rate*.431,.25),0))}
 for name,x in probes.items():
  x=x.astype('float32');ip=P/f'{rate}-{name}.raw';x.tofile(ip)
  for block in [37,511]:
   fat,color,gain=(100,100,36) if name in ['quiet_to_hot_noise','quiet_to_dc_plateau','quiet_to_nyquist'] else (72,41,0)
   out=P/f'{rate}-{name}-{block}';c=[str(P/'test'),str(rate),str(block),'2',str(ip),str(out),str(fat),str(color),str(gain)]
   r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
   r.update(probe=name,rate=rate,block=block,ceiling=4,fatness=fat,color=color,gain_db=gain,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='072',question='Actual adaptive4x versus same-topology fixed4x on new quiet-to-hot holdouts',kind='experiment',status='implemented_and_tested',method='Reused worker071/060 actual SDK paired runner and privately staged worker050 sources. Fixed reference bypasses selection only. Six new deterministic synthetic nonmusical quiet-to-hot fixtures, seed720317; 820ms whole record, hot begins340ms and ends650ms. Fresh/reset instance each pass, mono duplicated stereo, no warmup/exclusions/alignment/gain fit. Fatness/Color/Gain recorded per case. Mode2 ceiling=4x; limiter-only topology.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test'),'runner':sha256(A/'run.py')},scalar_results=rows,conclusions=['All outputs finite.' if all(r['finite'] for r in rows) else 'Nonfinite outputs retained.','Whole-record numerical preservation measured against actual same-topology fixed4x; see residuals.','Counters indicate selected modes and knee observations, not independent execution or safety certification.'],limits=['Synthetic Mac native evidence only; no timings, device execution, listening, independent aliasing, or fidelity-over1x claim.','Reference shares limiter-only source; not released full-core4x.','No decorrelated stereo or automation; lower-mode counters do not prove computational savings.','Knee audit uses base-rate limiter input, not independent interpolation-phase reconstruction.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'exact':sum(r['unequal_words']==0 for r in rows),'finite':all(r['finite'] for r in rows),'mode_frames':[sum(r['mode_frames'][i] for r in rows) for i in range(4)],'unsafe_lower_chunks':sum(r['unsafe_lower_chunks'] for r in rows),'worst_residual_peak':max(r['residual_peak'] for r in rows),'worst_residual_rms':max(r['residual_rms'] for r in rows)}))
