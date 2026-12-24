from pathlib import Path
import json,subprocess,sys,importlib.util,difflib
import numpy as np
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent; R=H.parents[3]; O=Path('/private/tmp/fatstack-r2-026');r=json.loads((H/'result.json').read_text());common=r['commands'][0];common=common[:common.index(str(O/'dsp-lab/tests/cpp/sparse.cpp'))]
test=O/'dsp-lab/tests/cpp/clip_bound.cpp';test.write_text((H/'clip_bound.cpp').read_text());primitive=[]
for san in [False,True]:
 cmd=common+(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else [])+[str(test),'-o',str(O/('clip-san' if san else 'clip'))];r['commands'].append(cmd);subprocess.run(cmd,check=True,capture_output=True);primitive.append(json.loads(subprocess.check_output([cmd[-1]],text=True)))
host=O/'trim_host.cpp';host.write_text((R/'experiments/adaptive-oversampling/host.cpp').read_text().replace('controls();e->setParameter(e,4','e->setParameter(e,0,1.f);controls();e->setParameter(e,4'))
cmd=common+[str(host),'-o',str(O/'host')];r['commands'].append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000)
 for f in [2,4,8]:
  a,_=study.render(SimpleNamespace(output=O,plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,str(f)+'x');b,_=study.render(SimpleNamespace(output=O,plugin=O/'manual.dylib'),x,48000,37,controls,str(f)+'x');rows.append({'workload':name,'factor':f,'output_trim_db':12,'controls':controls,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'metrics':study.score(a,b,48000)})
r['trim12_cases']=rows;r['primitive_bound_checks']=primitive;r['hashes'].update(clip_bound_source=sha256(test),trim_host_source=sha256(host),trim_host_binary=sha256(O/'host'),qualification_recipe=sha256(Path(__file__)))
r['scalar_results'].update(trim12_cases=len(rows),trim12_screen_passes=sum(z['metrics']['screen_pass'] for z in rows),primitive_checks=primitive[0]['samples'],primitive_bound_violations=primitive[0]['violations_above_one'],worst_normal_peak_dbfs=max(z['metrics']['residual_peak_dbfs'] for z in r['cases']),worst_trim12_peak_dbfs=max(z['metrics']['residual_peak_dbfs'] for z in rows),max_filtered_candidate_peak_dbfs=max(z['metrics']['candidate']['peak_dbfs'] for z in r['cases']))
r['trim12_bounds']=[dict(b,output_trim_max_linear=10**(.6),real_bound_including_trim=b['real_arithmetic_output_peak_bound']*10**(.6),float_allowance_including_trim=b['conservative_float_allowance']*10**(.6)) for b in r['bounds']]
r['conclusion']='15/15originaltrim0records and12/12maximumOutputtrim+12records pass unchanged engineering screens; NOT exact Float equality. Decimator pruning remains a bounded private candidate, not CMSIS/integrated or cost-qualified. No bound assumes final filtered output<=1; measured final peak exceeds1. Conditional Float clipper endpoint bound sampled, not universal libm proof.'
# Correct measured result statement mechanically if any maximum-trim case fails.
if r['scalar_results']['trim12_screen_passes']<len(rows):r['conclusion']='15/15trim0screens pass but maximumOutputtrim cohort has retained failures; decimator pruning NOTqualified. Conditional clipper-bound budgets remain separate from complete-record engineering gates; noCPUclaim.'
r['limits'].append('Output trim maximum is+12dB, distinct raw-core Gain maximum+36dB. AutoGain remains off; extrapolating arbitrary gain from measured cohort is not authorized.')
write_json(H/'result.json',r)
(H/'clip_bound.cpp').write_text(test.read_text());(H/'trim_host.patch').write_text(''.join(difflib.unified_diff((R/'experiments/adaptive-oversampling/host.cpp').read_text().splitlines(True),host.read_text().splitlines(True),fromfile='a/host.cpp',tofile='b/host.cpp')))
with (H/'dsp-lab.patch').open('a') as f:f.write(''.join(difflib.unified_diff([],test.read_text().splitlines(True),fromfile='/dev/null',tofile='b/tests/cpp/clip_bound.cpp')))
print(json.dumps(r['scalar_results']))
