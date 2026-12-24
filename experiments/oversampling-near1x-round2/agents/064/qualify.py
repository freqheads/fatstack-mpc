from pathlib import Path
import sys,json,importlib.util
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r2-064');sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
sp=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
rows=[]
for name,base in [('cmsis_lut',Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib')),('simd043',Path('/private/tmp/fatstack-r2-043/auto.dylib'))]:
 x,c=m.workload('quiet_bass',48000)
 for tag,p in [('baseline',base),('direct',OUT/name/'auto.dylib')]:
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=p),x,48000,37,c,'8x');assert t['actual_switches']==1 and t['replayed_frames']==64
  rows.append({'library':name,'variant':tag,'trace':t})
p=HERE/'result.json';a=json.loads(p.read_text());a['actual_transition_crosscheck']=rows;a['hashes'][str(Path(__file__))]=sha256(Path(__file__));a['reconstruct']=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(HERE/i) for i in ['run.py','witness.py','qualify.py']];write_json(p,a);print(json.dumps(rows))
