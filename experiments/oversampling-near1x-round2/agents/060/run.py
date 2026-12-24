from pathlib import Path
import json,shutil,subprocess,sys,difflib,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-060');B=Path('/private/tmp/fatstack-r2-041')
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
patch=[]
for name in ['LimiterIsland.h','Fatstack.cpp']:
 p=O/'src'/name;old=p.read_text();new=old
 if name=='LimiterIsland.h':
  needle='    void copy(float*const* destination,int count)const '
  assert needle in new
  new=new.replace(needle,'    // Borrow until next render/reset/reserve; caller reads only completed frames.\n    float* outputData(int channel) noexcept {return output[std::size_t(channel)].data();}\n'+needle)
 else:
  needle='commonCore.process(baseContext);island.copy(mainOutput,count);'
  assert needle in new
  new=new.replace('            island.begin(desired);','            mainOutput[0]=wet[0].data();mainOutput[1]=wet[1].data();\n            island.begin(desired);')
  new=new.replace(needle,'commonCore.process(baseContext);\n            mainOutput[0]=island.outputData(0);mainOutput[1]=island.outputData(1);')
 p.write_text(new);patch+=difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name)
(H/'candidate.patch').write_text(''.join(patch))
prior=json.loads((R/'experiments/oversampling-near1x-round2/agents/041/result.json').read_text());cmd=[s.replace(str(B)+'/src',str(O)+'/src').replace(str(B)+'/auto.dylib',str(O)+'/auto.dylib') for s in prior['commands'][0]]
subprocess.run(cmd,check=True,capture_output=True);commands=[cmd]
common=cmd[:cmd.index(str(O/'src/Fatstack.cpp'))];objects=[s for s in cmd if s.endswith('.o')]
s=O/'sdk-test.cpp';s.write_text((B/'sdk-test.cpp').read_text().replace(str(B)+'/src',str(O)+'/src'))
c=common+[str(s),*objects,'-o',str(O/'test')];commands.append(c);subprocess.run(c,check=True,capture_output=True);sdk=subprocess.run([str(O/'test')],check=True,capture_output=True,text=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
sp=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(sp);sp.loader.exec_module(recipe)
rows=[]
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(workload,48000)
 for block in [37,511]:
  for factor in ['1x','2x','4x','8x']:
   kw=dict(output=Path('/private/tmp/fatstack-stable-island-final'))
   y,t=study.render(SimpleNamespace(**kw,plugin=O/'auto.dylib'),x,48000,block,controls,factor)
   b,bt=study.render(SimpleNamespace(**kw,plugin=B/'auto.dylib'),x,48000,block,controls,factor)
   rows.append(dict(workload=workload,block=block,factor=factor,metrics=study.score(b,y,48000),trace_exact=t==bt,input_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
r=dict(worker_id='060',question='Remove final wrapper island-output copy using borrowed owned-buffer view',kind='experiment',status='implemented_and_tested',method='Full real SDK wrapper private041 (043 SIMD + exact mono sharing); expose existing owned vector storage through thin Fatstack accessor and read completed island buffer directly. Restore core wet output each internal capacity chunk. No generic kernel duplicated or changed; shared DSP Lab/CMSIS output buffers retained. No parameter read/write or dispatch timing changes. Input finite sanitization retained because NaN would otherwise miss callbackFloor addition.',commands=commands,scalar_results=dict(cases=len(rows),exact=sum(z['metrics']['unequal_float_words']==0 for z in rows),trace_exact=sum(z['trace_exact'] for z in rows)),sdk_stdout=sdk.stdout,sdk_stderr=sdk.stderr,cases=rows,hashes=dict(source={n:sha256(O/'src'/n) for n in ['Fatstack.cpp','LimiterIsland.h','FatstackCore.h']},parent_binary=sha256(B/'auto.dylib'),binary=sha256(O/'auto.dylib'),recipe=sha256(Path(__file__))),candidate_path=str(O/'auto.dylib'),conclusion='Final per-callback island output copy eliminated with no changed Float words or route traces in tested cohort; no CPU benefit measured.',limits=['Native Apple ARM64 full wrapper; not actual MPC, CPU, listening or universal equivalence.','Borrowed output valid only until next reserve/reset/render; wrapper consumes immediately. Nonempty complete stereo output only, existing SDK contract.','Existing041/043 approximation, filter, upstream alias and ceiling handover limitations retained.','32 tests cover same-topology preservation only; independent quality-over1x and direct fixed-factor CPU remain coordinator work.'])
write_json(H/'result.json',r);print(json.dumps(r['scalar_results']));print(sdk.stdout,sdk.stderr)
