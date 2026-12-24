from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-066');P.mkdir(exist_ok=True)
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
threshold=float.fromhex('0x1.4f8bp-17')
for rate in [48000,96000]:
 t=time_axis(rate,int(rate*1.5));x=np.zeros(len(t));levels=[0,0.9e-7,1.1e-7,0.9e-6,1.1e-6,threshold*.99,threshold*1.01,threshold*1.5,0,0]
 for j,level in enumerate(levels):
  m=(t>=j*.15)&(t<(j+1)*.15);x[m]=tone(t[m],997,level)
 x=x.astype('float32');ip=P/f'{rate}.raw';x.tofile(ip)
 for block in [37,511]:
  for ceiling in [1,2,3]:
   for gain in [0,1]:
    out=P/f'{rate}-{block}-{ceiling}-{gain}';c=[str(P/'test'),str(rate),str(block),str(ceiling),str(ip),str(out),str(gain)];r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
    r.update(rate=rate,block=block,ceiling=2**ceiling,auto_gain=gain,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),residual_peak_dbfs=db(np.max(np.abs(d)),floor=1e-300),residual_rms_dbfs=db(rms(d),floor=1e-300),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='066',question='Near-silent signals around gate thresholds and AutoGain energy floors',kind='experiment',status='implemented_and_tested',method='Private worker050 SDK full wrapper, paired adaptive/fixed same-graph using worker060 selection bypass and counters. Mono stereo 997Hz stepped peak amplitudes around1e-7,1e-6 and IdleGate threshold; initial silence and300ms ending silence. Fatness/Color100,Gain0; AutoGain off/on. Whole-record unfitted comparisons, no timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'FatstackCore.h':sha256(P/'src/FatstackCore.h'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test')},scalar_results=rows,signal={'gate_threshold':threshold,'segment_seconds':.15,'levels':levels,'input_energy_floor':1e-12,'wet_energy_floor':1e-14},conclusions=['Finite output and zero observed unsafe-lower chunks.' if all(r['finite'] and not r['unsafe_lower_chunks'] for r in rows) else 'FAIL: see cases.'],limits=['Peak levels bracket nominal energy-floor amplitudes; smoothed internal energy crossings are not instrumented.','Reference is same limiter-only candidate topology, not released full-core,1x or independent high-rate reference.','Idle gate1second settling not exhausted by300ms tail.','No CPU, hardware, listening, fidelity-over1x or universal safety claim.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'finite':all(r['finite'] for r in rows),'unsafe_lower':sum(r['unsafe_lower_chunks'] for r in rows),'worst_peak_dbfs':max(r['residual_peak_dbfs'] for r in rows),'lower_chunks':sum(r['lower_chunks'] for r in rows)}))
