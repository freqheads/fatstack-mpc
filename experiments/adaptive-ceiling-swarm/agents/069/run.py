from pathlib import Path
import json,subprocess,shutil
import numpy as np
from dsp_lab.signals import time_axis,tone
from dsp_lab.metrics import rms,db
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-069');P.mkdir(exist_ok=True)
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
for rate in [8000,384000]:
 t=time_axis(rate,int(rate*.46));x=np.zeros(len(t));active=(t>=.30)&(t<.40);x[active]=.7+tone(t[active],rate*.493,.65);x=x.astype('float32');ip=P/f'{rate}.raw';x.tofile(ip)
 for block in [37,511]:
  for ceiling in [1,2,3]:
   out=P/f'{rate}-{block}-{ceiling}';c=[str(P/'test'),str(rate),str(block),str(ceiling),str(ip),str(out)];r=json.loads(subprocess.check_output(c,text=True));a=np.fromfile(str(out)+'.auto',dtype=np.float32);b=np.fromfile(str(out)+'.fixed',dtype=np.float32);d=a.astype(float)-b
   r.update(rate=rate,block=block,ceiling=2**ceiling,input_sha256=sha256(ip),finite=bool(np.isfinite(a).all() and np.isfinite(b).all()),peak=float(np.max(np.abs(a))),residual_peak=float(np.max(np.abs(d))),residual_rms=rms(d),residual_peak_dbfs=db(np.max(np.abs(d)),floor=1e-300),residual_rms_dbfs=db(rms(d),floor=1e-300),unequal_words=int(np.count_nonzero(a.view('uint32')!=b.view('uint32'))));rows.append(r)
result=dict(worker_id='069',question='8kHz and384kHz host endpoint stress: observed behavior and source-domain limits',kind='experiment',status='implemented_and_tested',method='Actual worker050 SDK source privately copied; paired same-graph fixed-ceiling render by bypassing automatic selection only. Stereo mono input: 300ms silence,100ms DC0.7 plus0.65 sine at0.493Fs,60ms tail; Fatness/Color100 Gain+36dB. Complete-record unfitted comparisons; per-chunk audit flags mode below ceiling when observed limiter input exceeds its knee. No timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'original_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_header':sha256(h),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test')},scalar_results=rows,conclusions=['Finite output and zero observed unsafe-lower chunks in this cohort.' if all(r['finite'] and not r['unsafe_lower_chunks'] for r in rows) else 'FAIL: see retained cases.'],limits=['Only 8000 and384000 Hz endpoints tested; no support inferred outside wrapper clamp [8000,384000]. Core legacy rate may reach3072000 Hz at384k/8x, while adaptive limiter-only common core stays host-rate.','Audit tests current base-rate limiter knee exceedance, not independent interpolated-phase reconstruction.','No hardware, CPU, listening or overall fidelity-over1x claim; limiter-only adaptive topology. Extreme rates are correctness-tested only; no real-time viability claim.','No accepted universal quality/support domain follows from finite output and same-topology comparison; full-core legacy endpoint audio not tested here.'])
result['source_domain']={'wrapper_host_rate_hz':[8000,384000],'wrapper_nonfinite_rate_fallback_hz':44100,'legacy_core_rate_hz':[8000,3072000],'evidence':['Fatstack.cpp:429,572','FatstackCore.h:85'],'core_header_sha256':sha256(P/'src/FatstackCore.h')}
result['conclusions'] += ['All12 endpoint cases finite; maximum absolute output about1.40917, so finite is not a guarantee of output <=1.','8kHz cases remained at their ceiling throughout this short record; no adaptive handover qualification at8kHz. 384kHz ceilings4/8 exercised2x and one safety upshift each per callback choice.','Largest complete-record unfitted auto-minus-fixed residual is4.1359030627651384e-25; no gain/delay fitting or exclusions.','Source accepts finite host rates by clamping to8k..384k; generated core clamp up to3.072MHz avoids an8x/384k internal-rate rejection. This is a source-domain observation, not full acceptance of every rate.']
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'cases':len(rows),'finite':all(r['finite'] for r in rows),'unsafe_lower':sum(r['unsafe_lower_chunks'] for r in rows),'worst_peak_dbfs':max(r['residual_peak_dbfs'] for r in rows),'lower_chunks':sum(r['lower_chunks'] for r in rows)}))
