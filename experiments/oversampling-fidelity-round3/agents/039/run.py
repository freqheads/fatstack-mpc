from pathlib import Path
import subprocess,json,hashlib,difflib,shutil
H=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r3-039');I=T/'dsp-lab/src/dsp_lab/include';commands=[];fail=[];metrics={}
def run(c):
 commands.append(c);p=subprocess.run(c,capture_output=True,text=True)
 if p.returncode:fail.append({'command':c,'stdout':p.stdout,'stderr':p.stderr,'returncode':p.returncode})
 return p
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I)]
for san in [False,True]:
 c=base+(['-fsanitize=address,undefined']if san else[])+[str(H/'probe.cpp'),'-o',str(T/('san'if san else'probe'))]
 if not run(c).returncode:
  p=run([c[-1]])
  if not p.returncode:metrics['sanitized'if san else'native']=json.loads(p.stdout)
x=json.loads((H.parent/'038/result.json').read_text());c=next(c for c in x['commands']if '-dynamiclib'in c);c=[s.replace('fatstack-r3-038','fatstack-r3-039')for s in c];run(c)
# Same complete stereo records as 038, reference is 038 itself.
try:
 import sys,importlib.util,numpy as np
 from types import SimpleNamespace
 R=H.parents[3];sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 rows=[]
 for w in ['quiet_bass','busy_transients']:
  x,controls=recipe.workload(w,48000)
  for factor in ['2x','4x','8x']:
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r3-038/adaptive.dylib'));ref,_=study.render(args,x,48000,37,controls,factor,True);args.plugin=T/'adaptive.dylib';y,_=study.render(args,x,48000,37,controls,factor,True)
   rows.append({'workload':w,'factor':factor,'frames':len(y),'input_sha256':hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest(),'unequal_float_words':int(np.count_nonzero(np.asarray(ref,dtype=np.float32).view(np.uint32)!=np.asarray(y,dtype=np.float32).view(np.uint32)))})
 metrics['wrapper']=rows
 if any(row['unequal_float_words']for row in rows):fail.append({'wrapper':'unequal words'})
except Exception as e:fail.append({'wrapper_error':repr(e)})
doc=T/'dsp-lab/docs/ASSUMING_BOUNDED_FIR.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text((H/'README.md').read_text())
patch=''.join(difflib.unified_diff([],doc.read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/ASSUMING_BOUNDED_FIR.md'))
for rel in ['src/dsp_lab/include/dsp_lab/runtime_neon_bounded_symmetric_fir.hpp','src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp']:
 old=Path('/private/tmp/fatstack-r3-038/dsp-lab')/rel;new=T/'dsp-lab'/rel;patch+=''.join(difflib.unified_diff(old.read_text().splitlines(True),new.read_text().splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
(H/'dsp-lab.patch').write_text(patch)
a=Path('/private/tmp/fatstack-r3-038/src/LimiterIsland.h');b=T/'src/LimiterIsland.h';(H/'candidate.patch').write_text(''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
files=list(H.glob('*'))+list(I.glob('dsp_lab/runtime_*bounded*'))+[I/'dsp_lab/runtime_hermite_tanh_block.hpp',b,I/'dsp_lab/runtime_fir_f32.hpp',I/'dsp_lab/runtime_tanh_lut.hpp',Path('/private/tmp/fatstack-r3-038/adaptive.dylib'),T/'probe',T/'san',T/'adaptive.dylib']
r={'worker_id':'039','question':'Actual 512-cell postclip bound and explicit bounded-current/history certificate API','kind':'private DSP Lab proposal and contract tests','status':'completed'if not fail else'failures_retained','method':'Actual coefficient L1 with Float Horner enclosure; checked default plus explicit current precondition and internally maintained history certificate. Constant Hermite caller only; dynamic knee remains checked.','commands':commands,'scalar_metrics':metrics,'full_failures':fail,'hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in files if p.is_file()and p.name!='result.json'},'conclusion':'Bound below 2 validated for actual table; API exact under tested preconditions; no timing or quality claim.','limitations':['No CPU timing/hardware/listening','Bound proof assumes IEEE Float operations and unchanged compiler/nonfinite policy; no fenv trap equivalence','Wrapper screen limited to two workloads at 48 kHz, callback 37 and three factors','Trusted current input outside precondition is caller error and is not scanned'],'artifacts':{'runnable':str(H/'run.py'),'stage':str(T),'patch':str(H/'dsp-lab.patch')}}
(H/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'metrics':metrics,'failures':fail}))
