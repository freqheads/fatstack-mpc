from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-068');P.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',P/'src',dirs_exist_ok=True)
h=P/'src/LimiterIsland.h';s=h.read_text();s=s.replace('if(ceiling==0){safeFrames=0;', 'if(forceFixed){requested=ceiling;return;}\n        if(ceiling==0){safeFrames=0;')
needle='        change();\n        selectedFrames'
instrument='''        change();
        if(!forceFixed){bool hot=false;for(int n=0;n<count;++n)hot|=std::max(std::abs(left[n]),std::abs(right[n]))>=knees[n];unsafe+=hot;lower+=mode<ceiling;unsafeLower+=hot&&mode<ceiling;}
        selectedFrames'''
assert needle in s;s=s.replace(needle,instrument);h.write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
subprocess.run(cmd,check=True,capture_output=True)
shadowcmd=cmd.copy();shadowcmd.insert(1,'-DFATSTACK_ISLAND_SHADOW=1');shadowcmd[-1]=str(P/'shadow');subprocess.run(shadowcmd,check=True,capture_output=True)
rows=[]
for rate in [48000,192000]:
 t=time_axis(rate,int(rate*.46));x=tone(t,997,.01)+tone(t,rate*.37,.005);x[t>=.42]=0;x=x.astype('float32');ip=P/f'{rate}.raw';x.tofile(ip)
 for block in [37,511]:
  for ceiling in [1,2,3]:
   out=P/f'{rate}-{block}-{ceiling}';c=[str(P/'test'),str(rate),str(block),str(ceiling),str(ip),str(out)];r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
   sc=c.copy();sc[0]=str(P/'shadow');sc[-1]=str(out)+'.shadow';subprocess.run(sc,check=True,capture_output=True);shadow=np.fromfile(str(out)+'.shadow.auto',dtype=np.float32);r.update(shadow_unequal_words=int(np.count_nonzero(a.view('uint32')!=shadow.view('uint32'))),shadow_residual_peak=float(np.max(np.abs(a.astype(float)-shadow))),rate=rate,block=block,ceiling=2**ceiling,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),residual_peak_dbfs=db(np.max(np.abs(d)),floor=1e-300),residual_rms_dbfs=db(rms(d),floor=1e-300),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='068',question='Simultaneous Gain/Fatness/Color/Output changes at callback boundaries',kind='experiment',status='implemented_and_tested',method='Worker050 actual SDK source privately staged; Auto versus forced fixed ceiling and continuous-shadow Auto. Simultaneous physical setters at each block from300 to420ms alternate Gain -36/+36dB, Fatness0/100, Color0/100, Output-24/+12dB. Two-tone nonmusical input and40ms tail; whole records, no fitting. No timing',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test'),'shadow_binary':sha256(P/'shadow'),'runner':sha256(A/'run.py')},scalar_results=rows,conclusions=['Finite output and zero observed unsafe-lower chunks in this cohort; inspect shadow equality scalars separately.' if all(r['finite'] and not r['unsafe_lower_chunks'] for r in rows) else 'FAIL: see retained cases.'],limits=['Narrow stress cohort, not an independent certificate proof; same candidate source reference.','Audit tests current base-rate limiter knee exceedance, not independent interpolated-phase reconstruction.','Rapid every-block automation may largely retain the ceiling after first onset; no claim of universal safe automation.','No hardware, CPU, listening or overall fidelity-over1x claim; limiter-only adaptive topology.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'finite':all(r['finite'] for r in rows),'unsafe_lower':sum(r['unsafe_lower_chunks'] for r in rows),'worst_peak_dbfs':max(r['residual_peak_dbfs'] for r in rows),'lower_chunks':sum(r['lower_chunks'] for r in rows)}))
