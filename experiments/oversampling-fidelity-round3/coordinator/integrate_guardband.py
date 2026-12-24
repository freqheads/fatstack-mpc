"""Fatstack integration of008 declared guardband coefficients; preserve old failures."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
BASE=Path('/private/tmp/fatstack-r3-vector-hermite');OUT=Path('/private/tmp/fatstack-r3-guardband');COEFF=Path('/private/tmp/fatstack-r3-008/pair.npz');REPORT=HERE/'results/guardband-integration.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh source/output required')
write_json(HERE/'guardband-integration-plan.json',{'hypothesis':'Actual optimized wrapper uses008 quantized prototype, with exactly decimated/power-of-two scaled coefficients for lower factors. Preserve32frame group delay and scalar control policy; assess new intended pass/stop targets independently from oldfilter preservation.','coefficients':{'path':str(COEFF),'sha256':sha256(COEFF),'provenance':'agents/008 frozen plan and constrained_fir private DSP Lab API; this root recipe composes fixed generated coefficients, not a new generic design implementation.'},'targets':'At48k pass0..20k,stop28k..highrateNyquist, symmetry andphaseDC, engineering-only hypothesis. No approved product/audibility target; all20..24k/old24k failures retained.','factor_relation':'factor8 uses exact008Float32up/down; factor4=2*h8[::2],factor2=4*h8[::4] with exact Float power-of-two scaling; independently measure lower-factor response.','gate_policy':'Adaptive vs its OWN new fixed baseline for controller preservation; retain oldsamefactor failures as intentional filter change, never reclassify them as passes. Independent long-reference/1x comparisons still required.','scope':'No CPU/device/pin/production edits or listening claim.'})
commands=[]
try:
 shutil.copytree(BASE/'src',OUT/'src');h=np.load(COEFF,allow_pickle=False)['up'];d=np.load(COEFF,allow_pickle=False)['down'];assert h.dtype==np.float32 and np.array_equal(h,d)
 coeff=OUT/'src/GuardbandCoefficients.h';coeff.write_text('#pragma once\n#include <array>\n#include <vector>\n#include <stdexcept>\nnamespace fatstackGuardband {\ninline constexpr std::array<float,257> prototype={\n'+',\n'.join(' '+float(v).hex()+'f'for v in h)+'\n};\ninline std::vector<double> taps(int factor){\n if(factor!=2&&factor!=4&&factor!=8)throw std::invalid_argument("Unsupported Fatstack factor");\n int stride=8/factor;std::vector<double> result;result.reserve(32*factor+1);\n for(unsigned i=0;i<prototype.size();i+=stride)result.push_back(double(prototype[i])*stride);return result;\n}\n}\n')
 p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old.replace('#include <cstring>','#include "GuardbandCoefficients.h"\n#include <cstring>');a=s.index('            factor=f;std::vector<double> taps');b=s.index('            for(auto& tap:interpolation)',a);s=s[:a]+'            factor=f;auto taps=fatstackGuardband::taps(f);auto interpolation=taps;for(auto& t:interpolation)t*=f;\n'+s[b:];p.write_text(s)
 patch=''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/hermite/LimiterIsland.h',tofile='b/guardband/LimiterIsland.h'))+''.join(difflib.unified_diff([],coeff.read_text().splitlines(True),fromfile='/dev/null',tofile='b/guardband/GuardbandCoefficients.h'));(HERE/'guardband-wrapper.patch').write_text(patch)
 parent=json.loads((HERE/'results/vector-hermite.json').read_text());libraries={};sdk=[]
 for original in parent['commands']:
  if not('-dynamiclib'in original or any(str(v).endswith('/sdk-test.cpp')for v in original)):continue
  cmd=[]
  for v in original:
   if v.endswith('/sdk-test.cpp'):
    target=OUT/'sdk-test.cpp';target.write_text(Path(v).read_text().replace(str(BASE)+'/',str(OUT)+'/'));v=str(target)
   elif not v.startswith('-I'):v=v.replace(str(BASE)+'/',str(OUT)+'/')
   cmd.append(v)
  commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
  target=Path(cmd[cmd.index('-o')+1])
  if '-dynamiclib'in cmd:libraries[target.stem]=str(target)
  else:
   t=subprocess.run([str(target)],check=True,capture_output=True,text=True);sdk.append({'stdout':t.stdout,'stderr':t.stderr})
 responses=[]
 for factor in [2,4,8]:
  hh=np.asarray(h[::8//factor]*np.float32(8//factor),dtype=np.float32);f=np.unique(np.r_[np.linspace(0,factor/2,65537),20/48,28/48,.5]);_,H=freqz(hh.astype(float),worN=2*np.pi*f/factor);db=20*np.log10(np.maximum(abs(H),1e-30));responses.append({'factor':factor,'coeff_sha256':__import__('hashlib').sha256(hh.tobytes()).hexdigest(),'taps':len(hh),'delay_frames':(len(hh)-1)/factor,'individual_pass_max_abs_db':float(abs(db[f<=20/48]).max()),'individual_stop28_max_db':float(db[f>=28/48].max()),'old_stop24_max_db':float(db[f>=.5].max()),'phase_dc_max_error':float(max(abs(hh[r::factor].astype(float).sum()*factor-1)for r in range(factor)))})
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe);rows=[]
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,controls=recipe.workload(w,48000)
  for events in [False,True]:
   for factor in ['1x','2x','4x','8x']:
    args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'fixed.dylib');fixed,_=study.render(args,x,48000,128,controls,factor,events);args.plugin=OUT/'adaptive.dylib';y,trace=study.render(args,x,48000,128,controls,factor,events);args.plugin=BASE/'adaptive.dylib';old,_=study.render(args,x,48000,128,controls,factor,events);rows.append({'workload':w,'factor':factor,'events':events,'own_fixed_metrics':study.score(fixed,y,48000),'old_filter_metrics':study.score(old,y,48000),'trace':trace})
 write_json(REPORT,{'status':'complete','libraries':libraries,'method':'Actual CMSIS Float32 optimized wrapper; new filter response, same Hermite and control/state policies. Defaultgraph unchanged.','commands':commands,'sdk_tests':sdk,'responses':responses,'cases':rows,'summary':{'own_fixed_pass':sum(r['own_fixed_metrics']['screen_pass']for r in rows),'total':len(rows),'old_filter_pass':sum(r['old_filter_metrics']['screen_pass']for r in rows)},'hashes':{'recipe':sha256(Path(__file__)),'source':sha256(p),'coefficient_header':sha256(coeff),'coefficient_npz':sha256(COEFF)},'limits':['Engineering guardband hypothesis only;20..24k retained adverse cases, no audibility claim.','Ownfixed preservation does not establish independent reference gain.','Newfilter intentional, oldfilter waveform failures retained.','Core scheduling/cadence issues unchanged.','No CPU,hardware,listening or product promotion evidence.']});print('Guardband actualwrapper:',sum(r['own_fixed_metrics']['screen_pass']for r in rows),'/',len(rows),'ownfixed;oldfilter screens',sum(r['old_filter_metrics']['screen_pass']for r in rows));print(responses)
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','exception':str(exc),'stderr':stderr,'commands':commands});raise
