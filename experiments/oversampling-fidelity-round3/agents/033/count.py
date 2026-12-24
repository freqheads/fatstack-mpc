import json,shutil,subprocess,sys,importlib.util
from pathlib import Path
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r3-033');BASE=Path('/private/tmp/fatstack-r3-causal-compact')
r=json.loads((HERE/'result.json').read_text());cmd0=next(c for c in r['commands']if c[-1].endswith('/adaptive.dylib'))
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
counts=[]
for name,base in [('parent',BASE),('candidate',OUT)]:
 stage=OUT/('count-'+name);shutil.copytree(base/'src',stage/'src',dirs_exist_ok=True);shutil.copytree(base/'dsp-lab',stage/'dsp-lab',dirs_exist_ok=True)
 h=stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp';s=h.read_text().replace('#include <array>','#include <array>\n#include <cstdio>');s=s.replace('namespace dsp_lab::runtime {','namespace dsp_lab::runtime {\ninline std::uint64_t observedPushes=0,observedCopies=0;\nstruct CountDump {~CountDump(){std::fprintf(stderr,"WINDOW_COUNTS %llu %llu\\n",(unsigned long long)observedPushes,(unsigned long long)observedCopies);}};inline CountDump dumpCounts;');s=s.replace(' public:\n',' public:\n MonotonicWindow()=default;\n MonotonicWindow(const MonotonicWindow& other){*this=other;++observedCopies;}\n');s=s.replace(' T push(T value){',' T push(T value){\n  ++observedPushes;');h.write_text(s)
 cmd=[v.replace(str(OUT),str(stage))for v in cmd0];r['commands'].append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,c=recipe.workload(w,48000)
  args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=stage/'adaptive.dylib')
  command=study.command(args,'render',48000,128,c,'8x',True,len(x),1) if hasattr(study,'command')else None
  if command is None:
   command=[str(args.output/'host'),'render',str(args.plugin),'48000','128',*[str(v)for v in c],'3','1',str(len(x)),'1']
  q=subprocess.run(command,input=x.astype('<f4').tobytes(),capture_output=True,check=True);line=next(t for t in q.stderr.decode().splitlines()if t.startswith('WINDOW_COUNTS'));pushes,copies=map(int,line.split()[1:]);counts.append(dict(variant=name,workload=w,frames=len(x),window_pushes=pushes,window_copies=copies,output_sha256=__import__('hashlib').sha256(q.stdout).hexdigest()));r['commands'].append(command)
 r.setdefault('hashes',{})[str(h)]=sha256(h)
r['actual_window_work_counts']=counts
r['hashes'].update({str(p):sha256(p)for p in [HERE/'run.py',HERE/'count.py',HERE/'planner.patch',OUT/'src/LimiterIsland.h',BASE/'src/LimiterIsland.h',OUT/'adaptive.dylib',OUT/'fixed.dylib',OUT/'default.dylib',OUT/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp']})
write_json(HERE/'result.json',r);print(counts)
