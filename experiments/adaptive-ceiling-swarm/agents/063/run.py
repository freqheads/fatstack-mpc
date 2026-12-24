from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-063');P.mkdir(exist_ok=True)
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
 t=time_axis(rate,int(rate*.46));left=np.zeros(len(t));active=(t>=.30)&(t<.40);left[active]=.7+tone(t[active],rate*.493,.65)
 for label,gain in [('antiphase',-1.),('unequal_antiphase',-.125),('left_only',0.)]:
  x=np.stack([left,gain*left]).astype('float32');ip=P/f'{rate}-{label}.raw';x.tofile(ip)
  for block in [37,511]:
   for ceiling in [2,3]:
    out=P/f'{rate}-{label}-{block}-{ceiling}';c=[str(P/'test'),str(rate),str(block),str(ceiling),str(ip),str(out)];r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32).reshape(2,-1);b=np.fromfile(str(out)+'.fixed',dtype=np.float32).reshape(2,-1);d=a.astype(float)-b
    r.update(rate=rate,block=block,ceiling=2**ceiling,stereo=label,input_sha256=sha256(ip),input_mono_peak=float(np.max(np.abs(x.mean(axis=0)))),input_channel_peak=float(np.max(np.abs(x))),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),per_channel_residual_peak=[float(np.max(np.abs(z))) for z in d],residual_peak_dbfs=db(np.max(np.abs(d)),floor=1e-300),residual_rms_dbfs=db(rms(d),floor=1e-300),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='063',question='Actual unequal/antiphase stereo attacks: can mono cancellation hide unsafe limiter input?',kind='experiment',status='implemented_and_tested',method='Reuses worker060 instrumented paired actual SDK worker050 source runner with separate planar stereo inputs. 300ms silence,100ms DC0.7 plus0.65 sine at0.493Fs,60ms tail; opposite, one-eighth opposite, or zero right channel. Fatness/Color100 Gain+36dB; fresh instances. Complete-record unfitted per-channel comparisons versus same-graph fixed ceiling. Per-chunk audit uses max(abs(left),abs(right)), never summed mono. No timings.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test')},scalar_results=rows,conclusions=['Zero unsafe-lower chunks and finite outputs across stereo cohort.' if all(r['finite'] and not r['unsafe_lower_chunks'] for r in rows) else 'FAIL: see retained cases.'],limits=['Narrow synthetic stress cohort, not independent certificate proof; same candidate source reference.','Base-rate knee exceedance audit is not independent interpolated-phase reconstruction.','No CPU, hardware, listening, or overall fidelity-over1x claim. Limiter-only topology; no production changes.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'finite':all(r['finite'] for r in rows),'unsafe_lower':sum(r['unsafe_lower_chunks'] for r in rows),'worst_peak_dbfs':max(r['residual_peak_dbfs'] for r in rows),'lower_chunks':sum(r['lower_chunks'] for r in rows),'safety_upshifts':sum(r['safety_upshifts'] for r in rows)}))
