"""Plugin-specific metric falsification; no capture or reconstructed old audio."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from dsp_lab.signals import normal_noise,stereo
from dsp_lab.waveform import compare
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; R=A.parents[3]; T=Path('/private/tmp/fatstack-r4-076')
assert not (A/'PLAN.json').exists(), 'Use a fresh derivative; frozen outputs cannot be overwritten'
S=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src/dsp_lab')
old=R/'experiments/oversampling-fidelity-round3'
refs=[old/'agents/068/result.json',old/'agents/074/result.json',old/'agents/080/result.json',old/'coordinator/results/post-reference.json',A.parent/'044/result.json',A.parent/'045/result.json']
plan={'question':'Can unfitted raw delay-mismatched reference error reward attenuation, despite declared-delay identity rejecting attenuation?', 'input':'4096 independent stereo Gaussian numeric samples, sigma .1, seed76076, 257 startup zeros and 511 tail zeros; newly generated diagnostic, not historical audio', 'rate':48000,'declared_reference_delay':128,'declared_candidate_delay':32,'alignment':'Primary raw whole stereo record padded to common length; secondary add exactly96 leading zeros to candidate and96 trailing zeros to target; offset0, no fitted alignment/gain/trim','expected':'Raw half/mute RMS smaller than raw identity; declared-delay identity exact, attenuation and extra1-frame delay nonzero','scope':'Metric counterexample only; no actual plugin output or full-chain quality rerender','shared_api':'Existing signals.normal_noise/stereo, waveform.compare, provenance.sha256/write_json. No generic extension required.'}
write_json(A/'PLAN.json',plan)
write_json(A/'LOCK.json',{'plan':sha256(A/'PLAN.json'),'run':sha256(A/'run.py'),'retained_sources':{str(p.relative_to(R)):sha256(p) for p in refs},'shared_api_sources':{str(p):sha256(p) for p in [S/'signals.py',S/'waveform.py',S/'metrics.py',S/'provenance.py']}})
x=stereo(*normal_noise(.1,(2,4096),seed=76076));x[:257]=0;x[-511:]=0
ref=np.pad(x,((128,0),(0,0)));base=np.pad(x,((32,96),(0,0)))
variants={'identity':base,'half':base*np.float32(.5),'mute':np.zeros_like(base),'extra_delay1':np.pad(base,((1,0),(0,0)))}
rows=[]
for name,v in variants.items():
 n=max(len(ref),len(v));target=np.pad(ref,((0,n-len(ref)),(0,0)));v=np.pad(v,((0,n-len(v)),(0,0)))
 for policy in ['raw','declared96']:
  aa,bb=(target,v) if policy=='raw' else (np.pad(target,((0,96),(0,0))),np.pad(v,((96,0),(0,0))))
  m=compare(aa,bb,48000,offset=0)
  rows.append({'variant':name,'policy':policy,'metrics':m,'exact_words':bool(np.array_equal(aa.view('u4'),bb.view('u4'))),'output_sha256':hashlib.sha256(bb.tobytes()).hexdigest()})
lookup={(r['variant'],r['policy']):r for r in rows}
checks={'raw_half_rewards_attenuation':lookup['half','raw']['metrics']['residual_rms_dbfs']<lookup['identity','raw']['metrics']['residual_rms_dbfs'],'raw_mute_rewards_attenuation':lookup['mute','raw']['metrics']['residual_rms_dbfs']<lookup['identity','raw']['metrics']['residual_rms_dbfs'],'declared_identity_exact':lookup['identity','declared96']['exact_words'],'declared_half_rejected':not lookup['half','declared96']['exact_words'],'declared_delay1_rejected':not lookup['extra_delay1','declared96']['exact_words']}
retained={str(p.relative_to(R)):{'sha256':sha256(p),'status':'retained report read; not reexecuted'} for p in refs}
# Read retained scalars directly; never recreate absent original arrays.
r44=json.loads(refs[4].read_text());r45=json.loads(refs[5].read_text());r80=json.loads(refs[2].read_text())
write_json(A/'result.json',{'worker':'076','status':'completed_metric_witness_and_source_audit','plan':plan,'checks':checks,'failures':[k for k,v in checks.items() if not v],'measurements':rows,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'hashes':json.loads((A/'LOCK.json').read_text()),'retained_reports':retained,'retained_080_scalar_metrics':r80.get('scalar_metrics'),'historical_array_availability':{'/private/tmp/fatstack-r3-final-reference/records.npz':Path('/private/tmp/fatstack-r3-final-reference/records.npz').exists()},'commands':[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],'conclusion':'Raw delay-mismatched RMS rewards half amplitude and mute in this diagnostic. Declared96 identity is exact and rejects half amplitude/extra delay. Captured-clipping fidelity is conditional on upstream stream and control/gain histories; upstream aliases remain. Same-factor parity cannot establish improvement over1x. Neither 044 nor045 qualifies a fullchain oracle.','limits':['Fresh diagnostic is not actual plugin audio or recreation of deleted arrays. Retained report scalars are historical evidence only.','No new audio captures, full renders, CPU clocks, listening, hardware, production or dependency changes.','Exact identity rejection is a negative-control property, not an audibility cutoff. No numerical product gate approved.','Existing DSP Lab APIs suffice; no generic code, private extension, contracts patch or shared edits needed.'],'jobs_remaining':0})
print(json.dumps({'checks':checks,'rms':[(r['variant'],r['policy'],r['metrics']['residual_rms_dbfs']) for r in rows]}))
