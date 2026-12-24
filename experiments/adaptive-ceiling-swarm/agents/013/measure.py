"""Bounded new records:8x reference sufficiency versus64/128; no timings."""
import sys, hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
BASE=Path('/private/tmp/fatstack-stable-island-final')
OUT=Path(__file__).parent
rate=48000;n=9216;t=signals.time_axis(rate,n)
# Named distinct diagnostics frozen before first render; all have startup and tails.
a=signals.tone(t,17311,.42)+signals.tone(t,19517,.38)
b=signals.normal_noise(.55,n,seed=13013)*np.exp(-np.remainder(t,.023)/.002)
c=signals.tone(t,7319,.75)*np.where(np.remainder(t,.019)<.0095,1.,-1.)
fixtures={}
for name,v in [('hf_beating',a),('burst_noise',b),('phase_reversal',c)]:
 v[:512]=0;v[-1024:]=0
 fixtures[name]=signals.stereo(v,-.63*v)
libs={'1':(BASE/'island.dylib','1x'),'2':(BASE/'island.dylib','2x'),'4':(BASE/'island.dylib','4x'),'8':(BASE/'island.dylib','8x'),'64':(Path('/private/tmp/fatstack-swarm-005/64.dylib'),'8x'),'128':(Path('/private/tmp/fatstack-swarm-005/128.dylib'),'8x')}
report={'worker_id':'013','question':'Does fixed8x suffice versus converged64/128 on three distinct demanding complete records, and does failure preclude improvement over1x?','kind':'experiment','status':'measured','method':{'rate':rate,'frames':n,'controls':[100,80,18],'blocks':[37,128,511],'fresh_instance_per_render':True,'primary':'Every original stereo Float output including startup and tails; no fitting, trimming or normalization. Unchanged study.score engineering diagnostics; reference128x limiter-only topology,64/128 convergence tested per record.','signal_recipes':'HF beating17311/19517Hz amplitudes.42/.38; decaying seeded13013 noise bursts .023s period/.002s decay amplitude.55;7319Hz amplitude.75 phase reversals every.0095s;512zero startup and1024zero tail; right=-.63left.'},'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/013/measure.py'],'source_hashes':{str(p):sha256(p) for p in [Path(__file__),ROOT/'experiments/adaptive-oversampling/run_study.py',ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h',ROOT/'mpc-skin/plugins/Fatstack/src/FatstackCore.h']},'binaries':{k:{'path':str(p),'sha256':sha256(p),'request':q} for k,(p,q) in libs.items()},'host_sha256':sha256(BASE/'host'),'toolchain':toolchain(),'results':[]}
for (name,x),block in zip(fixtures.items(),[37,128,511]):
 ys={}
 for k,(p,q) in libs.items():
  ys[k],_=study.render(SimpleNamespace(output=BASE,plugin=p),x,rate,block,[100,80,18],q)
 scores={k:study.score(ys['128'],y,rate) for k,y in ys.items() if k!='128'}
 row={'probe':name,'block':block,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':{k:hashlib.sha256(y.tobytes()).hexdigest() for k,y in ys.items()},'versus128':scores,'rms_error_reduction_8x_over1x_db':scores['1']['residual_rms_dbfs']-scores['8']['residual_rms_dbfs']}
 report['results'].append(row)
 print(name,'64/128',scores['64']['screen_pass'],'8/128',scores['8']['screen_pass'],'8x improvement',row['rms_error_reduction_8x_over1x_db'],flush=True)
 write_json(OUT/'result.json',report)
report['conclusions']=['8x fails unchanged128x screens on all three new records.64/128 passes HF beating and phase reversals but FAILS burst-noise peak (-42.48dBFS versus -45 gate); that burst reference remains unqualified. On the two converged records8x reduces whole-record RMS reference error29.14/35.96dB versus1x, while still failing strict reference equivalence. Burst32.78dB reduction is exploratory only.','64/128 convergence and8x sufficiency are separate per-record diagnostics; see raw results.8x RMS improvement versus1x is reference-relative and does not require strict8x/128x equivalence.','Passing Auto-versus-fixed8x cannot establish8x fidelity; an exact copy of8x necessarily passes that check even when8x diverges from128x.']
report['limits']=['Only three new synthetic records on native macOS; no CPU timings, actual MPC, listening or representative licensed material.','006/009 show common finite-support filter response bias and near-Nyquist attenuation.64/128 agreement cannot validate a universal oracle or prove1x-to8x differences are only alias reduction.','007 establishes upstream host-rate compressor alias remains; limiter-only oversampling cannot repair all preclip aliasing.','Higher-factor/reference closeness is a numerical diagnostic, not subjective character or universal inaudibility. Gates unchanged and not user-approved hearing thresholds.']
write_json(OUT/'result.json',report)
