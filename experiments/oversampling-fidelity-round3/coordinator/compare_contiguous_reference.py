"""Fatstack actual new-filter wrappers against qualified captured-clipper reference."""
from pathlib import Path
import sys,json,ctypes,importlib.util
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=Path('/private/tmp/fatstack-r3-contiguous-reference-v2');REPORT=HERE/'results/contiguous-reference.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh output/report required')
OUT.mkdir();refs_path=Path('/private/tmp/fatstack-r2-084/actual-complete-records.npz');refs=np.load(refs_path);caplib_path=Path('/private/tmp/fatstack-r2-085/capture.dylib');caplib=ctypes.CDLL(str(caplib_path));caplib.postgain.restype=ctypes.c_float;post=caplib.postgain()
write_json(HERE/'contiguous-reference-plan.json',{'reference':'r2qualified003/084 support128 cutoff.49 clipper projection, captured actual limiterinputs/knees and constantFloatpostgain; same immutable actual4inputs/controls48k.','alignment':'Raw whole-record results plus analytically predeclared96frame candidate padding versus128reference latency. No fitted gain/delay/normalization/trimming. Product remains32.','goal':'Compare actual BALANCED,contiguous050,and BALANCED-contiguous wrappers at2/4/8 to released-equivalent1x. Preserve all adverse cases and oldfilter results.','limits':'Reference is not full-chain alias oracle and retains captured upstream aliases. Changedcutoff/support/Nyquist magnitude influence residuals; not alias-only or audibility metric. No CPU/hardware/listening qualification.'})
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('prior_fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
candidates={'balanced':Path('/private/tmp/fatstack-r3-balanced/adaptive.dylib'),'contiguous':Path('/private/tmp/fatstack-r3-contiguous/adaptive.dylib'),'balanced_contiguous':Path('/private/tmp/fatstack-r3-balanced-contiguous/adaptive.dylib')};rows=[];raw={}
def render(path,x,controls,factor):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=path),x,48000,128,controls,factor)[0]
for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(w,48000);capture_path=Path('/private/tmp/fatstack-r2-085')/(w+'-capture.npy');capture=np.load(capture_path);assert np.all(capture[:,3]==1)
 reference=(refs[w+'_long128']*np.float32(post)).astype(np.float32);reference_padded=np.pad(reference,((0,96),(0,0)));one=render(candidates['balanced'],x,controls,'1x');projected=np.pad(capture[:,4:6].astype(np.float32),((32,0),(0,0)))[:len(x)];exact=study.score(projected,one,48000);assert exact['unequal_float_words']==0;one_score=study.score(reference_padded,np.pad(one,((96,0),(0,0))),48000)
 row={'workload':w,'controls':controls,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'capture_sha256':sha256(capture_path),'one_exact_observed_core32':exact,'one_raw_vs_reference':study.score(reference,one,48000),'one_analytical96_vs_reference':one_score,'candidates':[]};raw[w+'_reference']=reference;raw[w+'_1x']=one
 for name,path in candidates.items():
  candidate_one=render(path,x,controls,'1x');assert study.score(projected,candidate_one,48000)['unequal_float_words']==0
  row.setdefault('candidate_1x_identity',{})[name]=True
  for factor in ['2x','4x','8x']:
   y=render(path,x,controls,factor);aligned=study.score(reference_padded,np.pad(y,((96,0),(0,0))),48000);row['candidates'].append({'candidate':name,'ceiling':factor,'raw_vs_reference':study.score(reference,y,48000),'analytical96_vs_reference':aligned,'rms_improvement_over1x_db':one_score['residual_rms_dbfs']-aligned['residual_rms_dbfs']});raw[w+'_'+name+'_'+factor]=y
 rows.append(row);print(w,[(v['candidate'],v['ceiling'],round(v['rms_improvement_over1x_db'],3))for v in row['candidates']])
with audio_workspace()as scratch:
 p=scratch/'records.npz';np.savez(p,**raw);(OUT/'records.npz').write_bytes(p.read_bytes())
write_json(REPORT,{'status':'complete','method':'Actual optimized wrapper outputs; independentfilterrecipe clipper projection with immutable captured actual inputs/control metadata. Complete stereo records, raw plus analytical96padding, no fit.','cases':rows,'hashes':{**{n:sha256(p)for n,p in candidates.items()},'recipe':sha256(Path(__file__)),'reference_records':sha256(refs_path),'capture_library':sha256(caplib_path),'raw':sha256(OUT/'records.npz')},'raw_records':str(OUT/'records.npz'),'limits':['Not a full-chain absolute oracle; stage-fixed captured upstream aliases remain.','Projection assumes unitygain/constantFloatpostgain,asserted here; no AG/Mix/state/ramp oracle.','Old.49support128reference differs from008guardband target; oldfilter anddeclared-new target objectives separated.','RMSgain over1x can be negative even when absolute errors tiny; no audibility threshold.','No CPU/MPC/listening claims.']})
