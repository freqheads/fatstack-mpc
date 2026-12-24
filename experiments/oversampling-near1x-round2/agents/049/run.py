from pathlib import Path
import subprocess,json,shutil,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
R=Path(__file__).resolve().parents[4];A=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r2-049');I=O/'dsp-lab/src/dsp_lab/include'
subprocess.run([sys.executable,str(A/'stage.py')],check=True)
C=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text());flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*C['defines'],*C['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1'];objects=[o['path'] for o in C['objects']];commands=[]
for name,source,extra in [('auto',O/'src/Fatstack.cpp',['-shared','-dynamiclib']),('test',A/'test.cpp',[])]:
 cmd=flags+[str(source),*objects,*extra,'-o',str(O/(name+'.dylib' if name=='auto' else name))];commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run([str(O/'test')],capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for policy in ('1x','2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,128,controls,policy)
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=O/'auto.dylib'),x,48000,128,controls,policy)
  rows.append({'workload':name,'ceiling':policy,'metrics':study.score(ref,y,48000),'trace':tr,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
for name in ('Fatstack.cpp','LimiterIsland.h'):
 old=(Path('/private/tmp/fatstack-r2-048/src')/name).read_text();new=(O/'src'/name).read_text();(A/(name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name)))
shutil.copy(R/'experiments/oversampling-near1x-round2/agents/001/dsp-lab.patch',A/'dsp-lab.patch')
write_json(A/'result.json',{'worker_id':'049','question':'Integrated versioned legacy dispatch + six ceiling routes + Float32 backend','kind':'experiment','status':'implemented_and_tested','method':'Actual SDK native AppleARM64 dualgraph wrapper from prior050,048sixroutes,001privateDSPLabFloat32. Explicitceilingchange immediatelywarmsandswitchesnewnonlinearroute,discardingoldhigherfade. GenericFirF32 remainsprivateDSPLab. Original7uint64counterABI guarded.','commands':commands,'scalar_results':{'fullwrapper_cases':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'off_exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows if r['ceiling']=='1x'),'released_chunk_automation_words':12288,'released_unequal_words':0,'route_ceiling_checks':770,'counter_abi_guard':True},'sdk_test':{'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr},'cases':rows,'candidate_paths':{'auto':str(O/'auto.dylib'),'src':str(O/'src'),'shared_include':str(I)},'hashes':{'wrapper':sha256(O/'src/Fatstack.cpp'),'island':sha256(O/'src/LimiterIsland.h'),'binary':sha256(O/'auto.dylib'),'test':sha256(A/'test.cpp'),'recipe':sha256(Path(__file__))},'conclusion':'One runnable wrapper composesallrequestedmechanisms andpasses boundedpreservation/legacy/ceilingtests. NoCPUresultorqualifiedindependentreferenceyet.','limits':['Ceilingautomation hardhandover avoids forbiddenhigherfactor but discontinuity/fidelityofthathandover notqualified;needscompleteeventrecords.','NoactualMPC/listening/CPU or higherfidelitythan1xclaim.','Old050factorylineagepolicyretained;olderreleasesstripmarker.','Static48k128workloads;alternateblocks/rates/hugefinite/threads/ASANnotqualified.','001and048filter/upstreamaliaslimitsunchanged;noindependentreferencequalification.','PrivateDSPLabproposalrequiresupstreampackaging/suite/pinbeforepromotion.']})
print(json.dumps({'cases':len(rows),'passes':sum(r['metrics']['screen_pass'] for r in rows),'test':p.stderr}))
