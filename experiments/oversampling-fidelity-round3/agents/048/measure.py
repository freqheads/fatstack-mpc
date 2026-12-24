import json,sys,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
H=Path(__file__).resolve().parent;R=H.parents[3];T=Path('/private/tmp/fatstack-r3-048');sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
rows=[];prefix=[];data={};fails=[]
def render(lib,x,rate=48000,block=128,f='8x'):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,rate,block,[30,20,-6],f)[0]
for rate in [8000,44100,48000,96000,192000]:
 n=int(rate*.16);t=np.arange(n)/rate;v=.001*np.sin(2*np.pi*min(21001,.43*rate)*t);x=np.column_stack([v,-.413*v]).astype('f4');x[-256:]=0
 for block in [1,37,128,511]:
  a=render(T/'adaptive.dylib',x,rate,block);b=render(T/'fixed.dylib',x,rate,block,'1x');old=render(Path('/private/tmp/fatstack-r3-planned/mono/adaptive.dylib'),x,rate,block)
  m=study.score(b,a,rate);rows.append({'rate':rate,'block':block,'cold_vs1x':m,'old_vs1x':study.score(b,old,rate)});data[f'quiet_{rate}_{block}']=a
  if m['unequal_float_words']:fails.append({'gate':'quiet_cold_exact1x','rate':rate,'block':block,'metrics':m})
for block in [1,37,128,511]:
 for onset in [0,31,63,511,11999,12000,12080]:
  t=np.arange(16013)/48000;v=.001*np.sin(2*np.pi*21001*t);x=np.column_stack([v,-.413*v]).astype('f4');hot=x.copy();hot[onset:onset+128]*=4000
  a=render(T/'adaptive.dylib',x,block=block);b=render(T/'adaptive.dylib',hot,block=block);bound=max(0,onset-32);p=float(abs(a[:bound]-b[:bound]).max())if bound else 0.;row={'block':block,'onset':onset,'before_onset_minus32_peak':p,'finite_output':bool(np.isfinite(b).all())};prefix.append(row)
  if p or not row['finite_output']:fails.append({'gate':'prefix_or_finite',**row})
  data[f'hot_{block}_{onset}']=b;data[f'input_{block}_{onset}']=hot
with audio_workspace()as w:
 p=w/'records.npz';np.savez(p,**data);(T/'records.npz').write_bytes(p.read_bytes())
build=json.load(open(T/'build.json'));paths=[H/'run.py',H/'measure.py',H/'coldstart.patch',T/'src/LimiterIsland.h',T/'adaptive.dylib',T/'fixed.dylib',T/'default.dylib',T/'records.npz',T/'policy.cpp',T/'policy',T/'sdk-test.cpp',T/'test',Path('/private/tmp/fatstack-stable-island-final/host')]
paths+=list((T/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp'))
write_json(H/'result.json',{'worker_id':'048','question':'Certified native1x only at known-zero cold start, until first actual unsafe sample','kind':'actual_runtime_prototype','status':'complete_with_limits'if not fails else 'complete_with_failures','method':'Private mono planned composition plus explicit cold permit; first unsafe sample permanently clears permit, warms up to64 prior frames and selects ceiling immediately. Existing quarter-second safe hold applies thereafter. Cap/rate changes revoke permit except initial ceiling choice before any sample. Finite checks reject MAX-overflow/NaN safety witnesses. Complete stereo records, no fit/trim.','commands':build['commands']+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(H/'measure.py')],'hashes':{str(p):sha256(p)for p in paths},'input_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest()for k,v in data.items()if k.startswith('input')},'scalar_metrics':{'quiet_records':len(rows),'quiet_word_exact1x':sum(q['cold_vs1x']['unequal_float_words']==0 for q in rows),'prefix_records':len(prefix),'prefix_failures':sum(q['before_onset_minus32_peak']!=0 for q in prefix),'direct_policy_checks':55},'sdk_runs':build['runs'],'quiet_cases':rows,'prefix_cases':prefix,'full_failures':fails,'conclusion':'Cold reset permits native1x before quarter-second hold; first unsafe frame revokes it. Initial response intentionally differs from filtered8x. No overall fidelity or performance promotion established.','limitations':['Numeric synthetic probes only; no CPU, MPC, hearing or production claims.','Original mono assertion passed because its later factor changes conservatively exercise FIR; this does not establish FIR activity during initial quiet span. Separate forced-hot SDK run also retained.','No independent full-chain reference or convergence proof; quiet exact1x means avoiding initial filter bias, not better-than1x quality.','55 direct policy checks use one-frame captures; complete wrapper prefix probes cover1/37/128/511 callbacks.','Safety nonfinite route checked; NaN audio itself need not produce finite output.','All plugin-specific policy local, installed DSP Lab primitives reused unchanged in private copied tree.'],'artifacts':{'runnable':str(H/'run.py'),'measurement':str(H/'measure.py'),'patch':str(H/'coldstart.patch'),'records':str(T/'records.npz'),'library':str(T/'adaptive.dylib')}})
print('quiet',len(rows),'exact',sum(q['cold_vs1x']['unequal_float_words']==0 for q in rows),'prefix',len(prefix),'failures',len(fails))
