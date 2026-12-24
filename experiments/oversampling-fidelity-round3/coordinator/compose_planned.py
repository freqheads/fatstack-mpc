"""Fatstack composition:033one-pass causal planner,039trusteddown,046deferredmono."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE=Path('/private/tmp/fatstack-r3-033');OUT=Path('/private/tmp/fatstack-r3-planned');REPORT=HERE/'results/planned-composition.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh output required')
write_json(HERE/'planned-composition-plan.json',{'components':['033one-pass planner onrootcompact034','039trusted NEONboundeddown,currentproof+historyfallback','046mono right-state copy immediately before firstdivergence'],
 'protocol':'Oneactualartifactpercomposition;64wholecohorts parent/ownfixed,SDKlegacy/chunks,9frozenprefix plus24NEWhold/fade-boundaryprefix pairs pervariant, and explicitmono-divergence tests. Allnewprefixinputs/criteria frozen here before outputs.',
 'new_prefix_onsets':[11999,12000,12001,12079,12080,12511,12512,12513],'new_prefix_blocks':[37,128,511],'prefix_gate':'Frozenstrictzero outputdifference beforeonset−32. Report tinyFloat andlargefailures withoutrelaxing; compareparent033underthesamecases too.',
 'limits':'Newtransparentlinearresponse neednotmatchfixed8; retainownfixedfailures. Prefixcases are targetednewadversaries, notrepresentativeaudio/hearingproof. NoCPU/device/pin/production changes.'})
commands=[];allrows=[];prefixrows=[];monorows=[];libraries={};sdk=[]
try:
 template=json.loads((HERE/'results/causal-compact.json').read_text())['commands']
 for variant in ['planned','trusted','mono']:
  stage=OUT/variant;shutil.copytree(BASE/'src',stage/'src');shutil.copytree(BASE/'dsp-lab',stage/'dsp-lab',ignore=shutil.ignore_patterns('build','*.egg-info','__pycache__'));p=stage/'src/LimiterIsland.h';old=p.read_text();s=old
  if variant!='planned':
   for name in ['runtime_neon_bounded_symmetric_fir.hpp','runtime_hermite_tanh_block.hpp']:shutil.copy2(Path('/private/tmp/fatstack-r3-039/dsp-lab/src/dsp_lab/include/dsp_lab')/name,stage/'dsp-lab/src/dsp_lab/include/dsp_lab'/name)
   s=s.replace('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>','#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\n#include <dsp_lab/runtime_neon_bounded_symmetric_fir.hpp>').replace('fatstackHermiteBlock;','fatstackHermiteBlock;\ninline const bool fatstackHermiteBounded2=fatstackHermiteBlock.softClipMagnitudeBound()<2.;').replace('std::array<Kernel,2> down;','std::array<dsp_lab::runtime::NeonBoundedSymmetricFirF32,2> down;').replace('down[c].configure(down32,std::size_t(64*f),unsigned(f));','down[c].configure(down32,std::size_t(64*f),unsigned(f),2.f);').replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','if(constantKnee && fatstackHermiteBounded2)\n                    down[c].processAssumingBounded(hi.data(),output[c].data(),std::size_t(count*factor));\n                else down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));')
  if variant=='mono':
   s=s.replace('#include <cstring>','#include <cstring>\n#include <cstdlib>').replace('std::uint64_t sharedFrames=0;','std::uint64_t sharedFrames=0;bool rightDeferred=false;').replace('sharedFrames=0;for(int c=0;','sharedFrames=0;rightDeferred=false;for(int c=0;')
   needle='                if(std::memcmp(&l,&r,sizeof(float))!=0){equalSinceReset=false;break;}}'
   assert s.count(needle)==1;s=s.replace(needle,needle+'\n            if(!equalSinceReset && rightDeferred){\n                if(!(up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0])))std::abort();\n                rightDeferred=false;\n            }')
   needle='                    bool copied=up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]);';assert s.count(needle)==1;s=s.replace(needle,'                    bool copied=true;rightDeferred=true;')
  p.write_text(s);(HERE/('planned-'+variant+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/planner033/LimiterIsland.h',tofile='b/'+variant+'/LimiterIsland.h')))
  libraries[variant]={}
  for c in template:
   if not('-dynamiclib'in c or any(str(v).endswith('/sdk-test.cpp')for v in c)):continue
   cmd=[]
   for v in c:
    if v.startswith('-I')and'/dsp-lab/'in v:continue
    if v.endswith('/sdk-test.cpp'):
     f=stage/'sdk-test.cpp';f.write_text(Path(v).read_text().replace('/private/tmp/fatstack-r3-causal-compact/',str(stage)+'/'));v=str(f)
    else:v=v.replace('/private/tmp/fatstack-r3-causal-compact/',str(stage)+'/')
    cmd.append(v)
   cmd.insert(1,'-I'+str(stage/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);dest=Path(cmd[cmd.index('-o')+1])
   if'-dynamiclib'in cmd:libraries[variant][dest.stem]=str(dest)
   else:
    t=subprocess.run([str(dest)],check=True,capture_output=True,text=True);sdk.append({'variant':variant,'stdout':t.stdout,'stderr':t.stderr})
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 def render(path,x,c,block=128,factor='8x',events=False):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=path),x,48000,block,c,factor,events)[0]
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,c=recipe.workload(w,48000)
  for block in [37,511]:
   for events in [False,True]:
    for f in ['1x','2x','4x','8x']:
     ref=render(BASE/'adaptive.dylib',x,c,block,f,events)
     for variant in libraries:
      stage=OUT/variant;y=render(stage/'adaptive.dylib',x,c,block,f,events);fixed=render(stage/'fixed.dylib',x,c,block,f,events);m=study.score(ref,y,48000)
      if variant=='planned':assert m['unequal_float_words']==0
      allrows.append({'variant':variant,'workload':w,'block':block,'events':events,'factor':f,'parent_metrics':m,'own_fixed_metrics':study.score(fixed,y,48000)})
 # Predeclared held/fade boundary cases plus all027 frozen geometries.
 onsets=[11999,12000,12001,12079,12080,12511,12512,12513]
 for block in [37,128,511]:
  for onset in onsets+[(15000//block)*block+i for i in [1,31,63]]:
   t=np.arange(22013)/48000;v=.07*np.sin(2*np.pi*21001*t);x=np.column_stack([v,-.413*v]).astype('<f4');hot=x.copy();hot[onset:onset+128]*=40
   for variant,path in [('parent033',BASE/'adaptive.dylib')]+[(n,OUT/n/'adaptive.dylib')for n in libraries]:
    a=render(path,x,[30,20,-6],block);b=render(path,hot,[30,20,-6],block);d=abs(a-b);prefixrows.append({'variant':variant,'block':block,'onset':onset,'prefix_before_onset_minus32_peak':float(d[:onset-32].max()),'prefix_before_onset_peak':float(d[:onset].max()),'strict_no_early_leak':not bool(np.any(d[:onset-32]))})
 for block in [37,128,511]:
  for f in ['2x','4x','8x']:
   for onset in [511,5007]:
    t=np.arange(18013)/48000;l=.45*np.sin(2*np.pi*997*t)+.1*np.cos(2*np.pi*11003*t);x=np.column_stack([l,l]).astype('<f4');x[onset:onset+3001,1]*=.731;x[-3000:]=0;c=[80,85,12]
    a=render(OUT/'trusted/adaptive.dylib',x,c,block,f);b=render(OUT/'mono/adaptive.dylib',x,c,block,f);m=study.score(a,b,48000);assert m['unequal_float_words']==0;monorows.append({'block':block,'factor':f,'divergence_onset':onset,'metrics':m})
 write_json(REPORT,{'status':'complete','libraries':libraries,'commands':commands,'sdk_tests':sdk,'cases':allrows,'prefix_cases':prefixrows,'mono_divergence_cases':monorows,'summary':{'records':len(allrows),'parent_screens_pass':sum(r['parent_metrics']['screen_pass']for r in allrows),'ownfixed_screens_pass':sum(r['own_fixed_metrics']['screen_pass']for r in allrows),'prefix_strict_failures':sum(not r['strict_no_early_leak']for r in prefixrows),'mono_word_exact_records':len(monorows)},'binary_hashes':{str(p):sha256(p)for n in libraries for p in(OUT/n).glob('*.dylib')},'source_hashes':{n:sha256(OUT/n/'src/LimiterIsland.h')for n in libraries},'recipe_sha256':sha256(Path(__file__)),'limits':['NoCPU,MPC,listeningoruniversalcausalityproof.','Strictprefixfailures(retained)maybefloatingbatchorderoractualtimeline; requirelocalization,nochangedthreshold.','Ownfixed8doesnotrepresenttransparentlinearproducttarget; intentionalfilter/native1xresponsechangesretained.','Boundtrustedentry onlyactualcertifiedconstant512table;dynamic-kneecheckedfallbackremains.','Mono isexactcomparedtootherwiseidenticaltrustedvariant ondeclaredcohort,notuniversalallstateproof.']});print('Composition',len(allrows),'parentpasses',sum(r['parent_metrics']['screen_pass']for r in allrows),'prefixstrictfail',sum(not r['strict_no_early_leak']for r in prefixrows),'monoexact',len(monorows))
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','error':str(exc),'stderr':stderr,'commands':commands,'completed_records':len(allrows),'completed_prefix':len(prefixrows)});raise
