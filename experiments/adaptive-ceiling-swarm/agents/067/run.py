from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-067');P.mkdir(exist_ok=True)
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
 t=time_axis(rate,int(rate*.46));active=(t>=.20)&(t<.40)
 for label,freqs in [('half_nyquist',[.24,.25,.26]),('folds',[.125,.25,.375,.49])]:
  x=np.zeros(len(t));x[active]=sum(tone(t[active],rate*f,.9/len(freqs)) for f in freqs);x=x.astype('float32');ip=P/f'{rate}-{label}.raw';x.tofile(ip)
  for block in [37,128]:
   for ceiling in [1,2,3]:
    for gain in [0,36]:
     out=P/f'{rate}-{label}-{block}-{ceiling}-{gain}';c=[str(P/'test'),str(rate),str(block),str(ceiling),str(ip),str(out),str(gain)];r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
     r.update(rate=rate,fixture=label,normalized_frequencies=freqs,gain_db=gain,block=block,ceiling=2**ceiling,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),residual_peak_dbfs=db(np.max(np.abs(d)),floor=1e-300),residual_rms_dbfs=db(rms(d),floor=1e-300),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='067',question='Highly correlated multitones around half-Nyquist and fold frequencies',kind='experiment',status='implemented_and_tested',method='Actual worker050 SDK source privately copied; paired same-graph fixed-ceiling render by bypassing automatic selection only. Stereo mono input: 200ms silence,200ms phase-correlated multitone,60ms tail; frequencies Fs*[.24,.25,.26] or Fs*[.125,.25,.375,.49], amplitudes sum to0.9; Fatness/Color100 Gain0/+36dB. Complete-record unfitted comparisons; per-chunk audit flags mode below ceiling when observed limiter input exceeds its knee. No timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test')},scalar_results=rows,conclusions=['Finite output and zero observed unsafe-lower chunks in this cohort.' if all(r['finite'] and not r['unsafe_lower_chunks'] for r in rows) else 'FAIL: see retained cases.'],limits=['Narrow stress cohort, not an independent certificate proof; same candidate source reference.','Audit tests current base-rate limiter knee exceedance, not independent interpolated-phase reconstruction.','No hardware, CPU, listening or overall fidelity-over1x claim; limiter-only adaptive topology.', '128x reference not used: its shared filter/upstream alias bias cannot independently certify folded-spur accuracy; this is paired ceiling preservation only.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'finite':all(r['finite'] for r in rows),'unsafe_lower':sum(r['unsafe_lower_chunks'] for r in rows),'worst_peak_dbfs':max(r['residual_peak_dbfs'] for r in rows),'lower_chunks':sum(r['lower_chunks'] for r in rows)}))
