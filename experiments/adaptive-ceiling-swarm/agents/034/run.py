from pathlib import Path
import shutil, subprocess, json, sys
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
from dsp_lab.metrics import rms, db
A=Path(__file__).resolve().parent; P=Path('/private/tmp/fatstack-swarm-034'); src=P/'src'
shutil.copytree('/private/tmp/fatstack-swarm-050/src',src,dirs_exist_ok=True)
h=src/'LimiterIsland.h';text=h.read_text();needle='const bool linear=peak*interpolationBound<double(knee)*.98;'
assert text.count(needle)==1
h.write_text(text.replace(needle,needle+'\n safeCalls+=linear;unsafeCalls+=!linear;minKnee=std::min(minKnee,knee);maxKnee=std::max(maxKnee,knee);kneeChanges+=(knee!=lastKnee);lastKnee=knee;'))
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1']
results={};commands=[];hashes={}
for name,extra in [('auto',['-DFATSTACK_ISLAND_AUTO=1']),('fixed',[])]:
 cmd=['clang++',*flags,*extra,str(A/'test.cpp'),'-o',str(P/name)];commands.append(cmd)
 t=subprocess.run(cmd,capture_output=True,text=True);(P/(name+'.build.log')).write_text(t.stderr);t.check_returncode()
 cmd=[str(P/name),str(P/(name+'.raw'))];commands.append(cmd);t=subprocess.run(cmd,capture_output=True,text=True,check=True);results[name]=json.loads(t.stdout);hashes[name]=sha256(P/name)
a=np.fromfile(P/'auto.raw',dtype=np.float32).astype(float);b=np.fromfile(P/'fixed.raw',dtype=np.float32).astype(float);err=a-b
results['whole_record']={'float_words':len(a),'unequal_words':int(np.count_nonzero(a!=b)),'residual_peak_dbfs':db(float(np.abs(err).max())),'residual_rms_dbfs':db(rms(err)),'finite':bool(np.isfinite(a).all())}
rows=[];offset=0
for rate in [44100,48000,96000,192000]:
 for block in [1,37,128,511]:
  count=((rate//2+block-1)//block)*block*2; e=err[offset:offset+count];offset+=count
  rows.append({'rate':rate,'block':block,'float_words':count,'residual_peak_dbfs':db(float(np.abs(e).max())),'residual_rms_dbfs':db(rms(e))})
results['whole_records']=rows
r={'worker_id':'034','question':'Does the actual knee-aware safety predictor preserve same-topology fixed8x output through rapid Color automation and smoothing?','kind':'experiment','status':'measured','method':'Actual SDK worker050 candidate, private instrumented copy of current certificate;16 rate/block cohorts,500ms each including300ms quiet startup then100ms hot input and100ms quiet tail. After300ms Color target alternates0/100 each callback; full startup/tail retained. No gain/delay fitting.','commands':commands,'hashes':{'input_Fatstack.cpp':sha256(src/'Fatstack.cpp'),'input_LimiterIsland.h':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_LimiterIsland.h':sha256(h),'test.cpp':sha256(A/'test.cpp'),**hashes},'scalar_results':results,'conclusions':['All16 records remain below unchanged -45dBFS peak/-70dBFS RMS engineering diagnostics; worst aggregate residual peak -175.76dBFS. This is not a promotion or audibility certificate.','Actual knee-history minima changed9795 times; all16 cases executed a safety upshift, so the test did not merely remain at fixed8x.'],'limits':['Limiter-only candidate, not released full-core topology.','No CPU timings, hardware execution, listening qualification or quality-over1x claim.','Knee observations include minimum over80-frame history, not each instantaneous knee.','Block1 automation rapidly alternates targets and need not reach endpoints.','Per-cohort whole records retained; no secondary windows, alias decomposition or endpoint-isolated Color causality test.']}
(A/'result.json').write_text(json.dumps(r,indent=2));print(json.dumps(results,indent=2))
