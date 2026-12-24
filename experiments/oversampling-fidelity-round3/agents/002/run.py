"""Repair private Fatstack experiment macro boundaries; actual SDK checks, no clocks."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE=Path('/private/tmp/fatstack-r2-uniform-clip')
TMP=Path('/private/tmp/fatstack-r3-002');TMP.mkdir(exist_ok=True)
shutil.copytree(BASE/'src',TMP/'src',dirs_exist_ok=True)
p=TMP/'src/Fatstack.cpp';old=p.read_text();s=old
# Preserve exactly the enabled branch; preprocessing now removes every reference
# to experiment-only members when the experiment is absent.
for body in [
'''if(adaptiveGraph) {
        commonCore.publicRateNotify(sampleRate);
        island.rateChanged(sampleRate);
}''',
'''if(adaptiveGraph) {
        island.reserve(requested);
}''',
'''{
        commonCore.prepare(sampleRate,capacity);
        commonCore.setLimiterObserver(&FatstackLimiterIsland::observe,&island);
        island.prepare(capacity,sampleRate);
}''']:
 assert s.count(body)==1
 s=s.replace(body,'#ifdef FATSTACK_LIMITER_ISLAND\n'+body+'\n#endif')
s=s.replace('        adaptiveGraph=pendingAdaptive;','''#ifdef FATSTACK_LIMITER_ISLAND
        adaptiveGraph=pendingAdaptive;
#else
        adaptiveGraph=false;
#endif''')
for start,end in [
('if(adaptiveGraph) {\n        commonCore.set(0,0);commonCore.set(1,safe(1));','} else {\n        for (auto& engine : engines) {'),
('if(adaptiveGraph) {\n        commonCore.set(0,0);commonCore.set(1,fatness);','} else {\n        for (auto& engine : engines) engine.parameters'),
('if(adaptiveGraph) {\n            island.begin(desired);','} else {\n            engines[static_cast<size_t>(activeMode)].render')]:
 assert s.count(start)==1 and s.count(end)==1
 s=s.replace(start,'#ifdef FATSTACK_LIMITER_ISLAND\n'+start)
 s=s.replace(end,'} else\n#endif\n{'+end[len('} else {'):])
s=s.replace('    bool adaptiveGraph=true, pendingAdaptive=true;','''#ifdef FATSTACK_LIMITER_ISLAND
    bool adaptiveGraph=true, pendingAdaptive=true;
#else
    bool adaptiveGraph=false, pendingAdaptive=false;
#endif''')
p.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/uniform/src/Fatstack.cpp',tofile='b/macro-guards/src/Fatstack.cpp')))
parent=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/results/uniform-clip-quality.json').read_text())
build=next(c for c in parent['commands']if '-dynamiclib'in c);commands=[];failures=[];libs={}
for mode in ['default','fixed','adaptive']:
 c=[v.replace(str(BASE)+'/src/',str(TMP)+'/src/') for v in build]
 c=[v for v in c if not v.startswith('-DFATSTACK_LIMITER_ISLAND') and not v.startswith('-DFATSTACK_ISLAND_AUTO')]
 if mode!='default':c.insert(1,'-DFATSTACK_LIMITER_ISLAND=1')
 if mode=='adaptive':c.insert(1,'-DFATSTACK_ISLAND_AUTO=1')
 c[c.index('-o')+1]=str(TMP/(mode+'.dylib'));commands.append(c)
 r=subprocess.run(c,capture_output=True,text=True)
 if r.returncode:failures.append({'stage':mode,'command':c,'returncode':r.returncode,'stderr':r.stderr})
 else:libs[mode]=TMP/(mode+'.dylib')
write_json(HERE/'builds.json',{'commands':commands,'failures':failures,'libraries':{k:str(v)for k,v in libs.items()}})
assert len(libs)==3,failures
# Enabled source-context and actual SDK legacy/chunk/ceiling guards remain.
tests=[]
for filename in ['sdk-test.cpp','matrix.cpp']:
 source=BASE/filename;target=TMP/filename;target.write_text(source.read_text().replace(str(BASE)+'/',str(TMP)+'/'))
 original=next(c for c in parent['commands']if any(v.endswith('/'+filename)for v in c))
 c=[v.replace(str(BASE)+'/',str(TMP)+'/')if not v.startswith('-I')else v for v in original];commands.append(c)
 r=subprocess.run(c,capture_output=True,text=True)
 if r.returncode:failures.append({'stage':filename,'stderr':r.stderr});continue
 run=subprocess.run([c[c.index('-o')+1]],capture_output=True,text=True);tests.append({'test':filename,'returncode':run.returncode,'stdout':run.stdout,'stderr':run.stderr});assert run.returncode==0,tests[-1]
# Fresh default compared with released graph, events/reset/rate/block/nonfinite.
legacy=[];oldstage=Path('/private/tmp/fatstack-stable-island-final');released=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
for rate in [48000,96000]:
 t=signals.time_axis(rate,16384);x=signals.stereo(signals.tone(t,1319.37,.35)+signals.normal_noise(.11,len(t),seed=rate),signals.tone(t,11379.1,.17));x[3000:4200]=0;x[3199,0]=np.nan;x[5907,1]=np.inf;x[8400,0]=-np.inf;data=x.astype('<f4').tobytes()
 for block in [1,37,128,511]:
  for factor in range(4):
   c=[str(oldstage/'contracts'),str(released),str(libs['default']),str(rate),str(block),str(factor),'1',str(len(x))];commands.append(c);r=subprocess.run(c,input=data,capture_output=True);assert r.returncode==0,r.stderr
   legacy.append({'rate':rate,'block':block,'factor':factor,'input_sha256':__import__('hashlib').sha256(data).hexdigest(),**json.loads(r.stdout)})
assert all(r['unequal']==0 and r['finite']for r in legacy)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(w,48000)
 for factor in ['1x','2x','4x','8x']:
  ref,_=study.render(SimpleNamespace(output=oldstage,plugin=BASE/'auto.dylib'),x,48000,37,controls,factor,True)
  y,tr=study.render(SimpleNamespace(output=oldstage,plugin=libs['adaptive']),x,48000,37,controls,factor,True)
  m=study.score(ref,y,48000);assert m['unequal_float_words']==0
  fixedref,_=study.render(SimpleNamespace(output=oldstage,plugin=oldstage/'island.dylib'),x,48000,37,controls,factor)
  fixed,_=study.render(SimpleNamespace(output=oldstage,plugin=libs['fixed']),x,48000,37,controls,factor)
  fm=study.score(fixedref,fixed,48000);assert fm['screen_pass']
  rows.append({'workload':w,'factor':factor,'adaptive_vs_original':m,'fixed_vs_old_F64_samefactor':fm,'trace':tr})
result={'worker_id':'002','question':'Repair compiled-out private prototype guards and validate default/fixed/adaptive SDK variants','kind':'implementation_and_regression','status':'passed_bounded_native','method':'Preprocessor guards around experiment-only member references; compiled-out fresh defaults are legacy. Macro-enabled arithmetic/source order unchanged. Three actual native SDK builds,32default records,16adaptive exact records and16fixed engineering screens; no clocks.','commands':commands,'sdk_tests':tests,'default_cases':legacy,'cases':rows,'failures':failures,'source_hashes':{p.name:sha256(p)for p in(TMP/'src').iterdir()if p.is_file()},'binary_hashes':{k:sha256(v)for k,v in libs.items()},'hashes':{'recipe':sha256(Path(__file__)),'candidate_patch':sha256(HERE/'candidate.patch'),'parent_source':sha256(BASE/'src/Fatstack.cpp'),'released':sha256(released)},'scalar_results':{'native_builds':len(libs),'default_exact_records':len(legacy),'default_float_words':sum(r['words']for r in legacy),'adaptive_word_exact_records':len(rows),'fixed_samefactor_screens':sum(r['fixed_vs_old_F64_samefactor']['screen_pass']for r in rows)},'runnable_candidates':{k:str(v)for k,v in libs.items()},'conclusion':'The prior compiled-out build failure is repaired in this private source. Default records match release word-for-word; enabled adaptive records match original uniform candidate exactly. Fixed variants use the same current optimized kernels and pass oldF64 samefactor engineering screens.','limits':['Native Apple ARM64 only, no MPC/ARM32 execution,CPU or listening claim.','Compiled-out prototype retains FSAC-aware state parser and differs from production source/state framing; audio equivalence is bounded, not universal chunk-byte identity.','Prior near-knee block partition/reference/fidelity/integration issues are not fixed by macro guards.','Uses existing multi-private-include recipe, not consolidated/package closure. Worker001 owns canonical shared consolidation.','Shared runtime arithmetic,SDK,production,pins,UI and old studies untouched.']}
write_json(HERE/'result.json',result);print(result['scalar_results'])
