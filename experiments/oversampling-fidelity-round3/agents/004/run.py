"""Kernel-matched native SDK factor qualification. No timing or source mutation."""
import hashlib, importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
TMP=Path('/private/tmp/fatstack-r3-004');TMP.mkdir(exist_ok=True)
BASE=Path('/private/tmp/fatstack-r3-002');SHARED=Path('/private/tmp/fatstack-r3-001/dsp-lab/src/dsp_lab/include')
shutil.copytree(BASE/'src',TMP/'src',dirs_exist_ok=True)
builds=json.loads((HERE.parent/'002/builds.json').read_text());commands=[];failures=[];libs={};runs=[]
for mode in ['fixed','adaptive']:
 original=next(c for c in builds['commands'] if c[c.index('-o')+1]==str(BASE/(mode+'.dylib')))
 c=[v.replace(str(BASE)+'/src/',str(TMP)+'/src/') for v in original if not v.startswith('-I/private/tmp/fatstack-r2')]
 c.insert(1,'-I'+str(SHARED));c[c.index('-o')+1]=str(TMP/(mode+'.dylib'));commands.append(c)
 p=subprocess.run(c,capture_output=True,text=True)
 runs.append({'stage':'build_'+mode,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 if p.returncode:failures.append(runs[-1])
 else:libs[mode]=TMP/(mode+'.dylib')
write_json(HERE/'builds.json',{'commands':commands,'runs':runs,'failures':failures})
if len(libs)!=2:raise RuntimeError('canonical builds failed; builds.json retains diagnostics')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
oldstage=Path('/private/tmp/fatstack-stable-island-final');released=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
rows=[]
def render(lib,x,block,controls,factor):
 args=SimpleNamespace(output=oldstage,plugin=lib)
 c=study.command(args,'render',48000,block,controls,factor,True,len(x));commands.append(c)
 return study.render(args,x,48000,block,controls,factor,True)
if '--resume' in sys.argv:
 rows=json.loads((HERE/'cases.json').read_text())['cases']
else:
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']:
  x,controls=recipe.workload('busy_transients' if w=='mono_hot' else w,48000)
  if w=='mono_hot':x[:,1]=x[:,0]
  input_hash=hashlib.sha256(x.tobytes()).hexdigest()
  for block in [37,128,511]:
   for factor in ['1x','2x','4x','8x']:
    ys={};traces={}
    for name,lib in [('fixed',libs['fixed']),('adaptive',libs['adaptive']),('prior_fixed',BASE/'fixed.dylib'),('prior_adaptive',BASE/'adaptive.dylib'),('old_F64',oldstage/'island.dylib')]:
     ys[name],traces[name]=render(lib,x,block,controls,factor)
    metrics={
     'canonical_fixed_vs_prior_fixed':study.score(ys['prior_fixed'],ys['fixed'],48000),
     'canonical_adaptive_vs_prior_adaptive':study.score(ys['prior_adaptive'],ys['adaptive'],48000),
     'fixed_vs_old_F64_samefactor':study.score(ys['old_F64'],ys['fixed'],48000),
     'adaptive_vs_kernel_matched_fixed':study.score(ys['fixed'],ys['adaptive'],48000)}
    if factor=='1x':
     release,_=render(released,x,block,controls,factor)
     metrics['fixed1x_vs_released1x']=study.score(release,ys['fixed'],48000)
     metrics['adaptive1x_vs_released1x']=study.score(release,ys['adaptive'],48000)
    row={'workload':w,'rate':48000,'block':block,'factor':factor,'controls':controls,'events':True,'frames':len(x),'input_sha256':input_hash,'output_sha256':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in ys.items()},'metrics':metrics,'traces':traces}
    rows.append(row)
    for name,m in metrics.items():
     exact=name.startswith('canonical_') or '1x_vs_released' in name
     if (m['unequal_float_words']!=0 if exact else not m['screen_pass']):failures.append({'stage':'output','workload':w,'block':block,'factor':factor,'comparison':name,'metrics':m})
  write_json(HERE/'cases.json',{'cases':rows,'failures':failures})
# SDK tests use original guarded source, sole canonical shared include.
for mode in ['fixed','adaptive']:
 text=(BASE/'sdk-test.cpp').read_text().replace(str(BASE)+'/src/',str(TMP)+'/src/')
 # Existing SDK ceiling checks are valid in both modes.
 source=TMP/('sdk-'+mode+'.cpp');source.write_text(text)
 c=next(c for c in commands if '-dynamiclib' in c and c[c.index('-o')+1]==str(libs[mode]))[:]
 c=[v for v in c if v not in ['-shared','-dynamiclib','-fPIC'] and not v.endswith('.o')]
 c[c.index(str(TMP/'src/Fatstack.cpp'))]=str(source)
 objects=[v for v in commands[0] if v.endswith('.o')];c[c.index('-o'):c.index('-o')]=objects
 c[c.index('-o')+1]=str(TMP/('sdk-'+mode));commands.append(c)
 p=subprocess.run(c,capture_output=True,text=True);runs.append({'stage':'sdk_build_'+mode,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 if p.returncode:failures.append(runs[-1]);continue
 p=subprocess.run([c[c.index('-o')+1]],capture_output=True,text=True);commands.append([c[c.index('-o')+1]]);runs.append({'stage':'sdk_run_'+mode,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 if p.returncode:failures.append(runs[-1])
# Hash actual source/compiler dependency closure, plus every linked vendor object.
deps={};depcommands=[]
for mode,lib in libs.items():
 c=next(c for c in commands if '-dynamiclib'in c and c[c.index('-o')+1]==str(lib))
 dc=[v for v in c if v not in ['-shared','-dynamiclib','-fPIC'] and not v.endswith('.o')];i=dc.index('-o');del dc[i:i+2];dc+=['-MM'];commands.append(dc)
 p=subprocess.run(dc,capture_output=True,text=True);depcommands.append({'mode':mode,'returncode':p.returncode,'stderr':p.stderr,'stdout':p.stdout})
 import shlex
 # clang make dependency escaping permits spaces in SDK path.
 paths=shlex.split(p.stdout.replace('\\\n',' ').split(':',1)[1]) if p.returncode==0 else []
 for path in paths+[v for v in c if v.endswith('.o')]:
  f=Path(path)
  if f.is_file():deps[str(f)]=sha256(f)
 if p.returncode:failures.append(depcommands[-1])
summary={'records':len(rows),'fixed_factors':['1x','2x','4x','8x'],'canonical_fixed_exact':sum(r['metrics']['canonical_fixed_vs_prior_fixed']['unequal_float_words']==0 for r in rows),'canonical_adaptive_exact':sum(r['metrics']['canonical_adaptive_vs_prior_adaptive']['unequal_float_words']==0 for r in rows),'old_F64_samefactor_screens':sum(r['metrics']['fixed_vs_old_F64_samefactor']['screen_pass'] for r in rows),'adaptive_samefactor_screens':sum(r['metrics']['adaptive_vs_kernel_matched_fixed']['screen_pass'] for r in rows),'released1x_exact':sum(r['metrics'].get('fixed1x_vs_released1x',{}).get('unequal_float_words')==0 for r in rows)}
result={'worker_id':'004','question':'Qualify current optimized kernel-matched fixed1/2/4/8 versus adaptive with canonical shared dependency','kind':'baseline_qualification','status':'bounded_native_pass' if not failures else 'bounded_native_failures_retained','method':'Rebuilt guarded002 fixed/adaptive SDK source against single001 canonical private DSP Lab include plus installed public headers. One runtime-selected fixed binary implements all four factor baselines; no independent fixed-factor algorithm or obsolete F64 CPU surrogate. Original five input profiles,48000Hz,37/128/511 callbacks, control events,startup,silence,partial final block and tails retained. Full unfitted Float32 comparisons. No clocks.','commands':commands,'build_and_sdk_runs':runs,'source_hashes':{str(p):sha256(p)for p in(TMP/'src').iterdir()if p.is_file()},'binary_hashes':{str(p):sha256(p)for p in [*libs.values(),BASE/'fixed.dylib',BASE/'adaptive.dylib',oldstage/'host',oldstage/'island.dylib',released]},'input_hashes':sorted(set(r['input_sha256']for r in rows)),'shared_dependency_hashes':deps,'dependency_commands':depcommands,'scalar_metrics':summary,'full_failures':failures,'cases_path':str(HERE/'cases.json'),'runnable_artifact':str(Path(__file__)),'factor_manifest':{f:{'library':str(libs['fixed']),'host_policy':f,'detector':'compiled out','kernel':'CMSIS F32 with current softClipReducedBlockPolicy<true>','topology':'host-rate compressor/filter + limiter island'}for f in ['1x','2x','4x','8x']},'adaptive_library':str(libs['adaptive']),'cost_separation':'Fixed and adaptive use identical kernel/source/flags; fixed compiles out automatic detector and fused-linear selection. Total callbacks still include common control/history/output work; eventual serial timings compare total costs and must not subtract estimated detector costs. This worker measures no costs.','conclusion':'See scalar_metrics and retained failures. Canonical dependency output tests qualify bounded kernel-matched baselines for subsequent serial whole-callback measurements; they do not demonstrate fidelity over1x.','limitations':['Native Apple ARM64 macOS only; no MPC execution,CPU,deadline,listening or promotion claim.','Existing limiter-island topology does not oversample upstream compressor.','Unchanged original samefactor screens are engineering thresholds,not audibility bounds.','Near-knee block dependence and independent-reference issues remain separate unresolved gates.','Default/legacy backend audited by002; canonical rebuild here is enabled fixed/adaptive only.','Fixed1x still includes island capture/history/copy; released1x baseline remains necessary.']}
write_json(HERE/'result.json',result);print(json.dumps(summary));print('failures',len(failures))
