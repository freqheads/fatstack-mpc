"""Fatstack whole-wrapper qualification for038 explicit NEON bounded decimator."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=Path('/private/tmp/fatstack-r3-neon-down');BASE=Path('/private/tmp/fatstack-r3-038');PARENT=Path('/private/tmp/fatstack-r3-guardband');SHARED=Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab');REPORT=HERE/'results/neon-down-wrapper.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh source/report required')
write_json(HERE/'neon-down-wrapper-plan.json',{'mechanism':'Only bounded postclip decimator038 changes, up/fused stayCMSIS; numerical regrouping tested against actualguardbandparent and ownfixed.','prior_failure':'R2all-FIR symmetricpreadd overflowsMAX;037input/historybound+orderedfallback retainsnegativewitness. This implementation uses explicit NEON nonfused multiply/add with stripe reduction. No speed claim.','root_correction':'038 already includes empty-copy guard; source is copied unchanged into one include root.','protocol':'Whole stereo startup/events/tails, no fits; old engineering screens preserved. Default/fixed/adaptive build usingonecoherentprivateDSPLabinclude. SDKlegacy/chunk/route assertions and sanitizeroldMAX witness.'})
commands=[]
try:
 shutil.copytree(BASE/'src',OUT/'src');shutil.copytree(SHARED,OUT/'dsp-lab',ignore=shutil.ignore_patterns('build','*.egg-info','__pycache__'))
 rel='src/dsp_lab/include/dsp_lab/runtime_neon_bounded_symmetric_fir.hpp';p=OUT/'dsp-lab'/rel;old=(BASE/'dsp-lab'/rel).read_text();s=old;assert 'if(b_.empty()||maximum_!=o.maximum_' in s;p.write_text(s);(HERE/'neon-down-parent-dsp-lab.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
 parent=json.loads((HERE/'results/guardband-integration.json').read_text());libraries={};tests=[]
 for original in parent['commands']:
  cmd=[]
  for v in original:
   if v.startswith('-I')and'/dsp-lab/'in v:continue
   if v.endswith('/sdk-test.cpp'):
    target=OUT/'sdk-test.cpp';target.write_text(Path(v).read_text().replace(str(PARENT)+'/',str(OUT)+'/'));v=str(target)
   else:v=v.replace(str(PARENT)+'/',str(OUT)+'/')
   cmd.append(v)
  cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);dest=Path(cmd[cmd.index('-o')+1])
  if '-dynamiclib'in cmd:libraries[dest.stem]=str(dest)
  else:
   t=subprocess.run([str(dest)],check=True,capture_output=True,text=True);tests.append({'stdout':t.stdout,'stderr':t.stderr})
 probe=OUT/'empty-copy.cpp';probe.write_text('#include <dsp_lab/runtime_neon_bounded_symmetric_fir.hpp>\n#include <cassert>\n#include <cmath>\nint main(){using K=dsp_lab::runtime::NeonBoundedSymmetricFirF32;K a,b;assert(!a.copySignalStateFrom(b));a.configure({.25f,0,.25f},4);float x[3]={std::numeric_limits<float>::max(),0,std::numeric_limits<float>::max()},y[3];assert(a.process(x,y,3));assert(std::isfinite(y[2]));assert(y[2]==std::numeric_limits<float>::max()*.5f);b.configure({.25f,0,.25f},4);assert(b.copySignalStateFrom(a));return 0;}\n')
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(OUT/'dsp-lab/src/dsp_lab/include'),str(probe),'-o',str(OUT/'contract')];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(OUT/'contract')],check=True,capture_output=True)
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe);rows=[]
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  for rate,block in [(48000,37),(96000,511)]:
   x,controls=recipe.workload(w,rate)
   for events in [False,True]:
    for f in ['1x','2x','4x','8x']:
     args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=PARENT/'adaptive.dylib');parent,_=study.render(args,x,rate,block,controls,f,events);args.plugin=OUT/'adaptive.dylib';y,trace=study.render(args,x,rate,block,controls,f,events);args.plugin=OUT/'fixed.dylib';fixed,_=study.render(args,x,rate,block,controls,f,events);rows.append({'workload':w,'rate':rate,'block':block,'events':events,'factor':f,'parent_metrics':study.score(parent,y,rate),'own_fixed_metrics':study.score(fixed,y,rate),'trace':trace})
 write_json(REPORT,{'status':'complete','libraries':libraries,'commands':commands,'sdk_tests':tests,'cases':rows,'summary':{'parent_pass':sum(r['parent_metrics']['screen_pass']for r in rows),'own_fixed_pass':sum(r['own_fixed_metrics']['screen_pass']for r in rows),'total':len(rows)},'hashes':{'recipe':sha256(Path(__file__)),'shared_header':sha256(p),'source':sha256(OUT/'src/LimiterIsland.h')},'limits':['Explicit NEON nonfused multiply/add and lane-stripe reduction; cost may be worse than CMSIS.','NoCPU/MPC/listening claim.','Approximate regrouping, not word-exactCMSIS; generic bounds are restricted, orderedfallback may differCMSIS reduction.','038source/report immutable; no root generic algorithm changes.','Guardbandresponse/HFfailures and corecausalschedulingissues inherited, not fixedhere.']});print('PASS NEONdown parent',sum(r['parent_metrics']['screen_pass']for r in rows),'ownfixed',sum(r['own_fixed_metrics']['screen_pass']for r in rows),'total',len(rows),'SDK+SANpass')
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','error':str(exc),'stderr':stderr,'commands':commands});raise
