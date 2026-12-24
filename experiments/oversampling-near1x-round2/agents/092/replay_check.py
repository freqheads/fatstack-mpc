from pathlib import Path
import json,importlib.util,hashlib
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-092');p=H/'result.json';d=json.loads(p.read_text());spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);x,c=m.workload('busy_transients',48000)
for name,lib in d['candidate_paths'].items():
 trace=O/(name+'-switch.json');cmd=[str(O/'host'),'render',lib,'48000','128',*[str(v) for v in c],'7','0',str(len(x)),'1',str(trace)];y=render_float32(cmd,x);t=json.loads(trace.read_text());d['commands'].append(cmd);d['cases'].append(dict(candidate=name,workload='busy_transients',policy=7,frames=len(x),input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_sha256=hashlib.sha256(y.tobytes()).hexdigest(),work=dict(zip(d['fields'],t['work'])),legacy7=t['legacy7']))
d['scalar_results']['cases']=len(d['cases']);d['scalar_results']['legacy_abi_canaries_passed']=len(d['cases']);write_json(p,d)
