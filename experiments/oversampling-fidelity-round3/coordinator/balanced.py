"""Fatstack measured-selection composition: CMSISdown,045permit,048coldpolicy."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE=Path('/private/tmp/fatstack-r3-045');COLD=Path('/private/tmp/fatstack-r3-048');OUT=Path('/private/tmp/fatstack-r3-balanced');REPORT=HERE/'results/balanced.json'
if OUT.exists()or REPORT.exists():raise SystemExit('Fresh source/output required')
write_json(HERE/'balanced-plan.json',{'selection_basis':'Interim2originalCMSISdown+045permitquiet~1.075x andhot~1.74;038/039downandsparse044lostnativeCPU. KeeporiginalCMSISdown/eagerstereo,sound008guardband/Hermite,033onepass,045permit; add048initialzero-historylinearpermit.','protocol':'Actualdefault/fixed/adaptive composition,SDKlegacyand048policy55,wholecold/events4inputs/allcaps/37+511,all9oldprefix+24newhold/fade-boundarypairs, cold-hot/MAX prefix. Strictzeroprefix beforeonset−32 kept; noCPUuntilquiet.','limits':'Deliberateinitiallinearresponse change, notfixed8preservation; existingguardband/fullbandandoldcommonCoregatelimits retained. NoMPC/listeningoruniversalproof.'})
commands=[];rows=[];prefix=[]
try:
 shutil.copytree(BASE/'src',OUT/'src');shutil.copytree(BASE/'dsp-lab',OUT/'dsp-lab',ignore=shutil.ignore_patterns('build','*.egg-info','__pycache__'));p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old.replace('double sampleRate=48000,interpolationBound=1;','bool initialLinearPermit=true;\n    double sampleRate=48000,interpolationBound=1;')
 s=s.replace('const bool linear=peak*interpolationBound<double(knee)*.98;','const bool linear=std::isfinite(left)&&std::isfinite(right)&&std::isfinite(kneeValue)&&peak*interpolationBound<double(knee)*.98;\n        if(!linear)initialLinearPermit=false;').replace('linear&&safeFrames>=std::uint64_t(sampleRate*.25)?','linear&&(initialLinearPermit||safeFrames>=std::uint64_t(sampleRate*.25))?').replace('if(initial)mode=previous=initial;','initialLinearPermit=true;if(initial)mode=previous=requested=initial+3;')
 needle='        sampleRate=rate;safeFrames=0;}'
 assert s.count(needle)==1;s=s.replace(needle,'        sampleRate=rate;safeFrames=0;initialLinearPermit=false;\n#ifdef FATSTACK_ISLAND_AUTO\n        if(mode>=4){warm(ceiling);mode=previous=requested=ceiling;remaining=0;}\n#endif\n    }')
 needle='        ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;}writeOffset=0;}'
 assert s.count(needle)==1;s=s.replace(needle,'        const bool cold=initialLinearPermit&&cursor==0&&ceiling==0;ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;\n#ifdef FATSTACK_ISLAND_AUTO\n        initialLinearPermit=cold;if(cold&&next)mode=previous=requested=next+3;\n#endif\n        }writeOffset=0;}')
 assert s!=old;p.write_text(s);(HERE/'balanced.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/permit045/LimiterIsland.h',tofile='b/balanced/LimiterIsland.h')))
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
     y=render(OUT/'adaptive.dylib',x,c,block,f,events);oldy=render(COLD/'adaptive.dylib',x,c,block,f,events);fixed=render(OUT/'fixed.dylib',x,c,block,f,events);rows.append({'workload':w,'block':block,'events':events,'factor':f,'vs_cold048':study.score(oldy,y,48000),'own_fixed':study.score(fixed,y,48000)})
 for block in [37,128,511]:
  for onset in [11999,12000,12001,12079,12080,12511,12512,12513]+[(15000//block)*block+i for i in [1,31,63]]:
   t=np.arange(22013)/48000;v=.07*np.sin(2*np.pi*21001*t);x=np.column_stack([v,-.413*v]).astype('<f4');hot=x.copy();hot[onset:onset+128]*=40;a=render(OUT/'adaptive.dylib',x,[30,20,-6],block);b=render(OUT/'adaptive.dylib',hot,[30,20,-6],block);d=abs(a-b);prefix.append({'block':block,'onset':onset,'pre_onset_minus32_peak':float(d[:onset-32].max()),'strict_no_early_leak':not bool(np.any(d[:onset-32]))})
 # Constant short fullband signals demonstrate actualcoldbehavior; compareactualmatchedfixed1x,notfinite8x.
 cold=[]
 for hz in [18000,20003.90625,22007.8125]:
  for amp in [.003,.03]:
   t=np.arange(7680)/48000;v=amp*np.sin(2*np.pi*hz*t);x=np.column_stack([v,.73*v]).astype('<f4');c=[70,85,0];one=render(OUT/'fixed.dylib',x,c,128,'1x');y=render(OUT/'adaptive.dylib',x,c);cold.append({'hz':hz,'amplitude':amp,'vs_native1x':study.score(one,y,48000)})
 write_json(REPORT,{'status':'complete','libraries':libs,'commands':commands,'policy_tests':tests,'cases':rows,'prefix_cases':prefix,'short_quiet_cases':cold,'summary':{'records':len(rows),'vs_cold048_screen_pass':sum(r['vs_cold048']['screen_pass']for r in rows),'own_fixed_pass':sum(r['own_fixed']['screen_pass']for r in rows),'prefix_strict_failures':sum(not p['strict_no_early_leak']for p in prefix),'short_quiet_native_word_exact':sum(r['vs_native1x']['unequal_float_words']==0 for r in cold)},'hashes':{'recipe':sha256(Path(__file__)),'source':sha256(p),**{n:sha256(Path(v))for n,v in libs.items()}},'limits':['NoCPU,MPCorlisteningqualification.','Guardbandisnormalized20/48;44.1kabsoluteband/IMDfailuresremain.','OldcommonCoregates/fixed44100clocknotrepairedbythispolicy.','Ownfixedpreservationscreensmayfailforintentionaltransparentresponse; independentprojectionseparate.','048downarithmeticdiffers;crossparentcomparisonisengineeringnotwordexact.']});print('Balanced',len(rows),'cold048passes',sum(r['vs_cold048']['screen_pass']for r in rows),'prefixfails',sum(not p['strict_no_early_leak']for p in prefix),'coldnativeexact',sum(r['vs_native1x']['unequal_float_words']==0 for r in cold))
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','error':str(exc),'stderr':stderr,'commands':commands,'records_completed':len(rows),'prefix_completed':len(prefix)});raise
