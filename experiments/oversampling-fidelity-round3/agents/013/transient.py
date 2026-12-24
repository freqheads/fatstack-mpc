import sys,json
from pathlib import Path
import numpy as np
from scipy.signal import upfirdn,firwin
sys.path.insert(0,'/private/tmp/fatstack-r3-013/dsp-lab/src')
from dsp_lab.provenance import sha256
p=Path(__file__).resolve().parent;t=Path('/private/tmp/fatstack-r3-013');z=np.load(t/'pair.npz');h=firwin(1025,.5,window=('kaiser',12),fs=8)
def clip(x):return np.where(abs(x)<=.95,x,np.sign(x)*(.95+.05*np.tanh((abs(x)-.95)/.05)))
def render(a,b,x):return np.stack([upfirdn(b,clip(upfirdn(8*a,x[:,c],up=8)),down=8) for c in range(2)],axis=1)
def pad(x,n,d=0):return np.pad(x,((d,n-len(x)-d),(0,0)))
rows=[];records={}
for amplitude in (.1,3.):
 x=np.zeros((2048,2));x[32]=[amplitude,-.7*amplitude];y=render(z['up'].astype(float),z['down'].astype(float),x);ref=render(h,h,x);base=clip(x);n=max(len(y)+96,len(ref));e=pad(y,n,96)-pad(ref,n);eb=pad(base,n,128)-pad(ref,n)
 rows.append({'amplitude':amplitude,'candidate_reference_rms':float(np.sqrt(np.mean(e*e))),'base1_reference_rms':float(np.sqrt(np.mean(eb*eb))),'candidate_reference_peak':float(abs(e).max()),'frames':n,'analytical_candidate_padding':96,'base1_padding':128,'raw_candidate_reference_rms':float(np.sqrt(np.mean((pad(y,n)-pad(ref,n))**2)))})
 for k,v in [('input',x),('candidate',y),('reference',ref)]:records[f'{amplitude}_{k}']=v
np.savez(t/'transient.npz',**records)
r=json.loads((p/'result.json').read_text());r['transient_cases']=rows;r['hashes'][str(t/'transient.npz')]=sha256(t/'transient.npz');r['hashes'][str(p/'transient.py')]=sha256(p/'transient.py');r['commands'].append('/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/013/transient.py');r['artifacts']['transients']=str(t/'transient.npz');r['method']['scope']='Float32 coefficients evaluated with Float64 convolution. Individual metrics describe decimator; product metrics use actual up*down response.';r['behavioral_contracts'].update(json.loads((p/'behavioral-contracts.json').read_text()));r['quality_over1x_adverse_diagnostics']=[c for c in r['nonlinear_cases'] if c['improvement_over1x_db']<0];r['status']='isolated_moment_filter_pass_quality_over1x_not_established';r['method']['nonlinear_probe']=r['method']['nonlinear_probe'].replace('tones 18/20/22/24k','tones80/701/18k/20k/22k/24k');(p/'result.json').write_text(json.dumps(r,indent=2));print(json.dumps(rows))
