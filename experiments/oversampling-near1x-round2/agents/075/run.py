from pathlib import Path
import sys,json,shutil,subprocess,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-075');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
s=O/'negative';shutil.copytree('/private/tmp/fatstack-r2-041/src',s,dirs_exist_ok=True)
p=s/'LimiterIsland.h';v=p.read_text();old='bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):\n                        (up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]));';assert old in v;p.write_text(v.replace(old,'bool copied=true; // DELIBERATELY INCORRECT: omit right state advancement'))
base=json.loads((R/'experiments/oversampling-near1x-round2/agents/041/result.json').read_text())['commands'][0]
cmd=[x.replace('/private/tmp/fatstack-r2-041/src',str(s)).replace('/private/tmp/fatstack-r2-041/auto.dylib',str(O/'negative.dylib')) for x in base]
subprocess.run(cmd,check=True,capture_output=True)
libs={'043':Path('/private/tmp/fatstack-r2-043/auto.dylib'),'041':Path('/private/tmp/fatstack-r2-041/auto.dylib'),'bounded_proxy':Path('/private/tmp/fatstack-r2-bounded-proxy/auto.dylib'),'negative_no_state_copy':O/'negative.dylib'}
rate=48000;n=19237;t=signals.time_axis(rate,n);wave=signals.tone(t,113,.0001)+signals.tone(t,791,.00002)
rows=[];inputs={}
for name,pos,amp in [('midfade_early',12031,.00015),('midfade_late',12441,.00015),('unequal_attack',12247,1.3),('rejoin_then_attack',14563,1.3),('right_only_attack',12619,1.8),('antiphase',12031,.00015),('hot_mono_then_unequal',3657,1.5)]:
 x=signals.stereo(wave,wave).astype(np.float32)
 if name=='hot_mono_then_unequal':x*=8000
 if name=='antiphase':x[:,1]=-x[:,0]
 elif name=='rejoin_then_attack':x[1703:1811,1]*=-.7;x[pos:pos+39,1]+=amp
 else:x[pos:pos+39,1]+=amp
 x[17000:]=0
 inputs[name]=hashlib.sha256(x.tobytes()).hexdigest()
 for block in [37,128]:
  for factor in ['4x','8x']:
   rendered={}
   for label,lib in libs.items():
    rendered[label]=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,rate,block,[0,0,0],factor,False)
   for label in ['041','bounded_proxy','negative_no_state_copy']:
    y,tr=rendered[label];ref=rendered['043'][0]
    rows.append(dict(case=name,event_frame=pos,block=block,factor=factor,candidate=label,input_sha256=inputs[name],metrics=study.score(ref,y,rate),trace=tr))
result=dict(worker_id='075',question='Stereo sharing eligibility loss midfade and unequal attack/state handover',kind='experiment',status='tested',method='Complete native current SDK wrapper records via maintained DSP Lab host transport/waveform metrics; fresh deterministic diagnostic input with unequal channel events inside expected .25s linear-route fade, rejoining histories and antiphase. Compare041 and bounded-proxy to043. Deliberate private negative omits right signal-state copy while retaining mono output sharing. No fitting/trimming/normalization.',commands=[cmd,[sys.executable,str(H/'run.py')]],source_hashes={str(p):sha256(p) for p in [H/'run.py',s/'LimiterIsland.h',s/'Fatstack.cpp',Path('/private/tmp/fatstack-r2-041/src/LimiterIsland.h'),Path('/private/tmp/fatstack-r2-043/src/LimiterIsland.h')]},binary_hashes={k:sha256(v) for k,v in libs.items()},input_hashes=inputs,cases=rows,scalar_results={label:dict(cases=sum(v['candidate']==label for v in rows),exact=sum(v['candidate']==label and v['metrics']['unequal_float_words']==0 for v in rows),screens=sum(v['candidate']==label and v['metrics']['screen_pass'] for v in rows),worst_peak_dbfs=max(v['metrics']['residual_peak_dbfs'] for v in rows if v['candidate']==label)) for label in ['041','bounded_proxy','negative_no_state_copy']},limits=['Native Apple ARM64 only, no MPC/hardware/listening or CPU evidence.','Event positions target expected fade by documented .25s detector plus512 fade; actual per-frame remaining was not instrumented, so full-wrapper midfade coverage is not independently proven.','Antiphase is a fallback test; exact antiphase sharing is not assumed.','Bounded proxy differs independently from041; exactness does not establish its integration with stereo sharing.','Signal inputs are synthetic nonmusical numeric diagnostics.'],conclusion='See scalar results: retain all failures. Negative must produce mismatches to establish state-copy sensitivity.')
write_json(H/'result.json',result);print(json.dumps(result['scalar_results']))
