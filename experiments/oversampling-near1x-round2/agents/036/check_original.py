from pathlib import Path
import sys,json,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import write_json,sha256
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,c=recipe.workload(name,48000)
 for factor in ('2x','4x','8x'):
  r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')),x,48000,128,c,factor)
  y,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-036/manual.dylib')),x,48000,128,c,factor)
  rows.append({'workload':name,'factor':factor,'metrics':study.score(r,y,48000),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
p=HERE/'result.json';r=json.loads(p.read_text());r['original_same_topology_cases']=rows;r['scalar_results']['original_fixed_passes']=sum(x['metrics']['screen_pass'] for x in rows);r['scalar_results']['original_fixed_cases']=len(rows);r['commands'].append(['/private/tmp/fatstack-1.3-release-venv/bin/python',str(Path(__file__))]);r['hashes']['original_comparison_recipe']=sha256(Path(__file__));write_json(p,r);print(r['scalar_results'])
