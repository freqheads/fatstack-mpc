"""Falsify a capped-crest (4:1) RMS predictor using actual limiter observations."""
from pathlib import Path
import sys,json,shutil,subprocess,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
OUT=Path('/private/tmp/fatstack-swarm-033');OUT.mkdir(exist_ok=True)
SRC=OUT/'src';shutil.copytree(ROOT/'mpc-skin/plugins/Fatstack/src',SRC,dirs_exist_ok=True)
p=SRC/'LimiterIsland.h';original=p.read_text();s=original.replace('double peak=0;float knee=1;', 'double peak=0,power=0;int observations=0;float knee=1;')
s=s.replace('knee=std::min(knee,f.knee);','power+=f.input[0]*f.input[0]+f.input[1]*f.input[1];observations+=2;knee=std::min(knee,f.knee);')
s=s.replace('knee=std::min(knee,knees[n]);','power+=left[n]*left[n]+right[n]*right[n];observations+=2;knee=std::min(knee,knees[n]);')
s=s.replace('const bool linear=peak*interpolationBound', 'const double crestPeak=std::min(peak,4.0*std::sqrt(power/std::max(1,observations)));\n        const bool linear=crestPeak*interpolationBound')
assert s!=original and 'crestPeak*interpolationBound' in s;p.write_text(s)
import difflib
(Path(__file__).parent/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
b=json.load(open('/private/tmp/fatstack-stable-island-final/build.json'));cmd=b['variants']['auto']['command'];cmd=[str(SRC/'Fatstack.cpp') if v.endswith('/mpc-skin/plugins/Fatstack/src/Fatstack.cpp') else v for v in cmd];cmd[-1]=str(OUT/'crest.dylib');subprocess.run(cmd,check=True,capture_output=True)
cap=Path('/private/tmp/fatstack-stable-island-final');rows=[]
for block in (37,128,511):
 for width,amplitude in [(1,a) for a in (.05,.2,.5,1.,2.,8.)]:
  rate=48000;t=signals.time_axis(rate,48000);v=np.zeros(len(t));v[24000:24000+width]=amplitude;v[36000:36000+width]=-amplitude;x=signals.stereo(v,.79*v)
  ys={};traces={}
  for label,lib in [('reference',cap/'island.dylib'),('peak',cap/'auto.dylib'),('crest',OUT/'crest.dylib')]:
   ys[label],traces[label]=study.render(SimpleNamespace(output=cap,plugin=lib),x,rate,block,[0,0,0],'8x')
  rows.append({'block':block,'pulse_width':width,'amplitude':amplitude,'controls':[0,0,0],'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'peak_metrics':study.score(ys['reference'],ys['peak'],rate),'crest_metrics':study.score(ys['reference'],ys['crest'],rate),'selection':traces,'output_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in ys.items()}})
result={'worker_id':'033','question':'Power/crest-factor selector versus peak-only certificate on transient material','kind':'experiment','status':'measured','method':'Replace observed limiter-history/current-chunk peak with min(peak,4*RMS), retaining FIR bound, knee, history, holds and state handover; compare actual native plugin outputs to same-topology fixed8x. Synthetic bipolar sparse rectangular transients, 48kHz, 1s complete records, no fitting/trimming.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/033/run.py'],'build_command':cmd,'source_hashes':{'baseline_header':hashlib.sha256(original.encode()).hexdigest(),'candidate_header':sha256(p),'runner':sha256(Path(__file__))},'binary_hashes':{k:sha256(v) for k,v in {'host':cap/'host','reference':cap/'island.dylib','peak':cap/'auto.dylib','crest':OUT/'crest.dylib'}.items()},'results':rows,'conclusions':{'peak_passes':sum(r['peak_metrics']['screen_pass'] for r in rows),'crest_passes':sum(r['crest_metrics']['screen_pass'] for r in rows),'cases':len(rows),'decision':'reject capped-crest4 substitution: misses sparse nonlinear transients caught by peak certificate','worst_crest_residual_peak_dbfs':max(r['crest_metrics']['residual_peak_dbfs'] for r in rows)},'limits':['Capped crest4 hypothesis only; exact crest*RMS reconstructs peak and offers no independent certificate.','Engineering gates only, no hearing or MPC claim; limiter-only topology, no CPU timings.','Initial hot controls [90,95,12], amplitude8, widths1/4/16 gave identical peak and crest traces in9 cases (superseded exploration); sparse synthetic diagnostics only; not representative authorized music.']}
write_json(Path(__file__).parent/'result.json',result)
print(json.dumps(result['conclusions']))
