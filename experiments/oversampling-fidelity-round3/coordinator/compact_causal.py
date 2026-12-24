"""Fatstack034 value-preserving Off fast path and dead-path storage removal."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE=Path('/private/tmp/fatstack-r3-034');OUT=Path('/private/tmp/fatstack-r3-causal-compact');REPORT=HERE/'results/causal-compact.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh output required')
write_json(HERE/'causal-compact-plan.json',{'mechanism':'Remove034three unreachablelinearPathobjects and all unusedfusedFIRstorage/preparation; nonlinearpaths2/4/8 retained. ExplicitOff plannerbypass; nochangein value() orcausaldecisionmath.','correction':'034warm/rendercallsiteguards ALREADY skiplinearFIR. Rootinitialreadmissedthis; no newlinearFIRsavingcreditedtoroot. This is storage/setup/Offplanning simplification only untilmeasured.','gates':'Fullrecordwordequalityto034 incl1/2/4/8 andevents; allfrozen9prefixpairswordequality/noearlyleak;SDKlegacy/chunks/routes. No fenv/trap equivalence promise when unused arithmeticremoved.','memory':'benchmarkFirScratchBytes reports islandobject+listedvectorcapacities only, notRSSorcompleteallocator/phaseobjectoverhead.','profile':'Normaladaptive/fixed/default;SHADOWdebugworkaccountingnotqualified.'})
commands=[]
try:
 shutil.copytree(BASE/'src',OUT/'src');shutil.copytree(BASE/'dsp-lab',OUT/'dsp-lab',ignore=shutil.ignore_patterns('build','*.egg-info','__pycache__'))
 p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old.replace('bool linearOnly=false;','').replace('std::array<Kernel,2> down,fused;','std::array<Kernel,2> down;').replace('std::array<Path,6> paths;','std::array<Path,3> paths;')
 a=s.index('            std::vector<float> g(65,0);');z=s.index('            for(int c=0;c<2;++c){up[c].configure',a);s=s[:a]+s[z:]
 s=s.replace('down[c].reset();fused[c].reset();','down[c].reset();').replace('!linearOnly&&','').replace('bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):\n                        (up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]));','bool copied=up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]);').replace('                if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}\n','')
 s=s.replace('for(int i=0;i<6;++i){paths[std::size_t(i)].linearOnly=i>=3;','for(int i=0;i<3;++i){').replace('+p.fused[c].storageBytes()','')
 needle='        if(count>1){';assert s.count(needle)==1;s=s.replace(needle,'        if(ceiling==0){renderSpan(left,right,knees,legacyL,legacyR,gains,active,post,count);return;}\n'+needle)
 needle='        for(int n=0;n<count;++n)automatic(left+n,right+n,knees+n,1);';assert s.count(needle)==1;s=s.replace(needle,'        if(ceiling==0){requested=0;safeFrames=0;}\n        else for(int n=0;n<count;++n)automatic(left+n,right+n,knees+n,1);')
 assert 'linearOnly'not in s and'fused['not in s;p.write_text(s);(HERE/'causal-compact.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/causal034/LimiterIsland.h',tofile='b/compact/LimiterIsland.h')))
 parent=json.loads((HERE/'results/guardband-integration.json').read_text());libs={};sdk=[]
 for c in parent['commands']:
  cmd=[]
  for v in c:
   if v.startswith('-I')and'/dsp-lab/'in v:continue
   if v.endswith('/sdk-test.cpp'):
    t=OUT/'sdk-test.cpp';t.write_text(Path(v).read_text().replace('/private/tmp/fatstack-r3-guardband/',str(OUT)+'/'));v=str(t)
   else:v=v.replace('/private/tmp/fatstack-r3-guardband/',str(OUT)+'/')
   cmd.append(v)
  cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);dest=Path(cmd[cmd.index('-o')+1])
  if'-dynamiclib'in cmd:libs[dest.stem]=str(dest)
  else:
   t=subprocess.run([str(dest)],check=True,capture_output=True,text=True);sdk.append({'stdout':t.stdout,'stderr':t.stderr})
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 def render(lib,x,c,block,factor,events=False):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,block,c,factor,events)[0]
 rows=[]
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,c=recipe.workload(w,48000)
  for block in [37,511]:
   for factor in ['1x','2x','4x','8x']:
    oldy=render(BASE/'adaptive.dylib',x,c,block,factor,True);y=render(OUT/'adaptive.dylib',x,c,block,factor,True);m=study.score(oldy,y,48000);assert m['unequal_float_words']==0,(w,block,factor);rows.append({'workload':w,'block':block,'factor':factor,'events':True,'metrics':m})
 witnesses=np.load(BASE/'prefix-witnesses.npz',allow_pickle=False);prefix=[]
 for block in [37,128,511]:
  for offset in [1,31,63]:
   tag=f'b{block}-o{offset}';x=witnesses[tag+'-input'];hot=witnesses[tag+'-hotinput'];a=render(OUT/'adaptive.dylib',x,[30,20,-6],block,'8x');b=render(OUT/'adaptive.dylib',hot,[30,20,-6],block,'8x');assert a.tobytes()==witnesses[tag+'-output'].tobytes();assert b.tobytes()==witnesses[tag+'-hotoutput'].tobytes();onset=(15000//block)*block+offset;d=abs(a-b);assert not np.any(d[:onset-32]);prefix.append({'block':block,'offset':offset,'parent_words_exact':True,'prefix_before_onset_minus32_peak':float(d[:onset-32].max())})
 # Actual source-context storage report; includes no clocks.
 memory=[]
 template=next(c for c in parent['commands']if any(str(v).endswith('/sdk-test.cpp')for v in c))
 for name,stage in [('parent',BASE),('compact',OUT)]:
  f=OUT/(name+'-storage.cpp');f.write_text('#include "'+str(stage/'src/Fatstack.cpp')+'"\n#include <cstdio>\nint main(){for(int n:{128,511}){FatstackSkin s;s.prepare(48000,n);std::printf("%d %zu\\n",n,s.benchmarkFirScratchBytes());}}\n');cmd=[]
  for v in template:
   if v.startswith('-I')and'/dsp-lab/'in v:continue
   if v.endswith('/sdk-test.cpp'):v=str(f)
   cmd.append(v)
  cmd.insert(1,'-DFATSTACK_FIR_BENCHMARK=1');cmd.insert(1,'-I'+str(stage/'dsp-lab/src/dsp_lab/include'));cmd[cmd.index('-o')+1]=str(OUT/(name+'-storage'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);r=subprocess.run([cmd[cmd.index('-o')+1]],check=True,capture_output=True,text=True);memory.append({'variant':name,'stdout':r.stdout})
 write_json(REPORT,{'status':'complete','libraries':libs,'commands':commands,'sdk_tests':sdk,'cases':rows,'prefix_cases':prefix,'reported_island_storage':memory,'hashes':{'recipe':sha256(Path(__file__)),'source':sha256(p),'parent_source':sha256(BASE/'src/LimiterIsland.h')},'limits':['No CPU timing,MPCorlisteningclaim.','StorageBytes is not processRSSorcompleteallocatoraccounting.','No newlinearFIRelision: parentcallsitealreadyexcludedthatwork.','Existing034causal/response limits andoldcommonCoregates retained.','SHADOWprofileworksemantics notqualified; noFPexception/trapequality.']});print('PASS compact64word-exact records,9frozenprefixpairs,SDK21;',memory)
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','error':str(exc),'stderr':stderr,'commands':commands});raise
