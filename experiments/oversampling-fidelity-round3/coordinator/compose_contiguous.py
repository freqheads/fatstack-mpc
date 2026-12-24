"""Compose the causal BALANCED controller with contiguous sparse kernels."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
BASE=Path('/private/tmp/fatstack-r3-balanced');COLD=BASE
SPARSE=Path('/private/tmp/fatstack-r3-contiguous');OUT=Path('/private/tmp/fatstack-r3-balanced-contiguous')
REPORT=HERE/'results/balanced-contiguous.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh source/output required')
write_json(HERE/'balanced-contiguous-plan.json',{'method':'Preserve BALANCED causal planner and cold policy; replace only nonlinear Path implementation with the exact-050 contiguous sparse proposal. Remove unreachable linear Path/fused storage.','reason':'Qualify a prospective composition before CPU selection and holdout lock; avoid relying on the older050 chunk planner.','protocol':'Default/fixed/adaptive actual builds, SDK and048 policy tests,64 complete parent comparisons and33 strict prefix pairs.','limits':['No CPU or hardware claim.','Sparse arithmetic differs slightly from original CMSIS down; engineering and exact gates remain distinct.','Storage estimate does not include sparse heap payload; do not claim memory reduction.']})
commands=[];rows=[];prefix=[]
try:
 shutil.copytree(BASE/'src',OUT/'src');shutil.copytree(SPARSE/'dsp-lab',OUT/'dsp-lab',ignore=shutil.ignore_patterns('build','dist','*.egg-info','__pycache__'))
 header='src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp'
 shutil.copyfile(BASE/'dsp-lab'/header,OUT/'dsp-lab'/header)
 (OUT/'dsp-lab/docs/MONOTONIC_WINDOW.md').write_text('Finite ordered-value extreme over the latest N samples including current. N is positive at compile time. T has caller-defined units; Compare(a,b) means a dominates b (greater_equal maximum, less_equal minimum). push(value) returns the extreme with one chronological update per sample. Each instance owns fixed arrays; push/reset do not allocate or throw for standard scalar/comparator types. reset empties the window; ordinary value copies preserve signal state. Calls require external serialization; nonfinite input, custom throwing comparators and counter wrap are unqualified. A monotonic window introduces no audio delay itself. Example: MonotonicWindow<float,3> w; w.push(1); w.push(4); returns4. See tests/cpp/monotonic_window_test.cpp for the executable oracle.\n')
 shutil.copyfile(ROOT/'experiments/oversampling-fidelity-round3/agents/022/contracts.cpp',OUT/'dsp-lab/tests/cpp/monotonic_window_test.cpp')
 with (OUT/'dsp-lab/docs/RUNTIME_DSP.md').open('a')as f:f.write('\nPrivate [finite monotonic window contract](MONOTONIC_WINDOW.md) and executable oracle accompany the contiguous sparse composition.\n')
 source=(SPARSE/'src/LimiterIsland.h').read_text();path=source[source.index('    struct Path {'):source.index('    std::array<Frame,128> history{};')]
 path=path.replace('bool linearOnly=false;','').replace('down,fused;','down;').replace('fused[c].configure(g,64);','').replace('fused[c].reset();','').replace('!linearOnly&&','')
 path=path.replace('bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):\n                        (up[1].copySignalStateFrom(up[0])&&(factor==2?down[1].copySignalStateFrom(down[0]):sparse[1].copySignalStateFrom(sparse[0])));','bool copied=up[1].copySignalStateFrom(up[0])&&(factor==2?down[1].copySignalStateFrom(down[0]):sparse[1].copySignalStateFrom(sparse[0]));')
 path=path.replace('                if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}\n','')
 assert 'linearOnly'not in path and'fused['not in path
 p=OUT/'src/LimiterIsland.h';old=p.read_text();start=old.index('    struct Path {');end=old.index('    dsp_lab::runtime::MonotonicWindow<double,81>')
 s=old[:start]+path+old[end:];s=s.replace('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>','#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\n#include <dsp_lab/runtime_bounded_sparse_composition.hpp>');p.write_text(s)
 (HERE/'balanced-contiguous.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/balanced/LimiterIsland.h',tofile='b/balanced-contiguous/LimiterIsland.h')))
 template=json.loads((HERE/'results/causal-compact.json').read_text())['commands'];libs={};tests=[]
 for c in template:
  if not('-dynamiclib'in c or any(str(v).endswith('/sdk-test.cpp')for v in c)):continue
  cmd=[]
  for v in c:
   if v.startswith('-I')and'/dsp-lab/'in v:continue
   if v.endswith('/sdk-test.cpp'):
    f=OUT/'sdk-test.cpp';f.write_text(Path(v).read_text().replace('/private/tmp/fatstack-r3-causal-compact/',str(OUT)+'/'));v=str(f)
   else:v=v.replace('/private/tmp/fatstack-r3-causal-compact/',str(OUT)+'/')
   cmd.append(v)
  cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);dest=Path(cmd[cmd.index('-o')+1])
  if'-dynamiclib'in cmd:libs[dest.stem]=str(dest)
  else:
   r=subprocess.run([str(dest)],capture_output=True,text=True);tests.append({'name':'sdk_original','exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr});r.check_returncode()
 # Independently retained048 initial/rate/change/MAX policy code, sourceincludeonlyrepointed.
 policy=OUT/'policy.cpp';policy.write_text((ROOT/'experiments/oversampling-fidelity-round3/agents/048/policy.cpp').read_text().replace('/private/tmp/fatstack-r3-048/',str(OUT)+'/'));cmd=[v.replace(str(OUT/'sdk-test.cpp'),str(policy)).replace(str(OUT/'test'),str(OUT/'policy'))for v in commands[-1]];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);r=subprocess.run([str(OUT/'policy')],capture_output=True,text=True);tests.append({'name':'048_initial_policy','exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr});r.check_returncode()
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 def render(lib,x,c,block=128,f='8x',events=False):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,block,c,f,events)[0]
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,c=recipe.workload(w,48000)
  for block in [37,511]:
   for events in [False,True]:
    for f in ['1x','2x','4x','8x']:
     y=render(OUT/'adaptive.dylib',x,c,block,f,events);oldy=render(COLD/'adaptive.dylib',x,c,block,f,events);fixed=render(OUT/'fixed.dylib',x,c,block,f,events);rows.append({'workload':w,'block':block,'events':events,'factor':f,'vs_balanced':study.score(oldy,y,48000),'own_fixed':study.score(fixed,y,48000)})
 for block in [37,128,511]:
  for onset in [11999,12000,12001,12079,12080,12511,12512,12513]+[(15000//block)*block+i for i in [1,31,63]]:
   t=np.arange(22013)/48000;v=.07*np.sin(2*np.pi*21001*t);x=np.column_stack([v,-.413*v]).astype('<f4');hot=x.copy();hot[onset:onset+128]*=40;a=render(OUT/'adaptive.dylib',x,[30,20,-6],block);b=render(OUT/'adaptive.dylib',hot,[30,20,-6],block);d=abs(a-b);prefix.append({'block':block,'onset':onset,'pre_onset_minus32_peak':float(d[:onset-32].max()),'strict_no_early_leak':not bool(np.any(d[:onset-32]))})
 # Constant short fullband signals demonstrate actualcoldbehavior; compareactualmatchedfixed1x,notfinite8x.
 cold=[]
 for hz in [18000,20003.90625,22007.8125]:
  for amp in [.003,.03]:
   t=np.arange(7680)/48000;v=amp*np.sin(2*np.pi*hz*t);x=np.column_stack([v,.73*v]).astype('<f4');c=[70,85,0];one=render(OUT/'fixed.dylib',x,c,128,'1x');y=render(OUT/'adaptive.dylib',x,c);cold.append({'hz':hz,'amplitude':amp,'vs_native1x':study.score(one,y,48000)})
 write_json(REPORT,{'status':'complete','libraries':libs,'commands':commands,'policy_tests':tests,'cases':rows,'prefix_cases':prefix,'short_quiet_cases':cold,'summary':{'records':len(rows),'vs_balanced_screen_pass':sum(r['vs_balanced']['screen_pass']for r in rows),'own_fixed_pass':sum(r['own_fixed']['screen_pass']for r in rows),'prefix_strict_failures':sum(not p['strict_no_early_leak']for p in prefix),'short_quiet_native_word_exact':sum(r['vs_native1x']['unequal_float_words']==0 for r in cold)},'hashes':{'recipe':sha256(Path(__file__)),'source':sha256(p),**{n:sha256(Path(v))for n,v in libs.items()}},'limits':['No CPU, MPC or listening qualification; inherited fullband and upstream limits remain.','Guardbandisnormalized20/48;44.1kabsoluteband/IMDfailuresremain.','OldcommonCoregates/fixed44100clocknotrepairedbythispolicy.','Ownfixedpreservationscreensmayfailforintentionaltransparentresponse; independentprojectionseparate.','048downarithmeticdiffers;crossparentcomparisonisengineeringnotwordexact.']});print('Balanced',len(rows),'balanced passes',sum(r['vs_balanced']['screen_pass']for r in rows),'prefixfails',sum(not p['strict_no_early_leak']for p in prefix),'coldnativeexact',sum(r['vs_native1x']['unequal_float_words']==0 for r in cold))
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','error':str(exc),'stderr':stderr,'commands':commands,'records_completed':len(rows),'prefix_completed':len(prefix)});raise
