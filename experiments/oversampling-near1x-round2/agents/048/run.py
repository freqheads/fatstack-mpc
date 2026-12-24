from pathlib import Path
import shutil,subprocess,json,sys,difflib,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-048');OUT.mkdir(exist_ok=True)
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
shared=OUT/'dsp-lab';shutil.copytree('/private/tmp/fatstack-r2-001/dsp-lab',shared,dirs_exist_ok=True)
inc=shared/'src/dsp_lab/include';h=stage/'LimiterIsland.h';original=h.read_text();s=original
s=s.replace('int factor=2;', 'int factor=2;bool linearOnly=false;')
s=s.replace('std::array<Kernel,2> down;', 'std::array<Kernel,2> down,fused;')
s=s.replace('for(int c=0;c<2;++c){up[c].configure(up32', '''std::vector<float> g(65,0);for(int n=0;n<65;++n){double sum=0;for(int k=0;k<int(up32.size());++k){int j=n*f-k;if(j>=0&&j<int(down32.size()))sum+=double(up32[k])*double(down32[j]);}g[n]=float(sum);}
            for(int c=0;c<2;++c)fused[c].configure(g,64);
            for(int c=0;c<2;++c){up[c].configure(up32''')
s=s.replace('up[c].reset();down[c].reset();','up[c].reset();down[c].reset();fused[c].reset();')
s=s.replace('up[c].process(in.data(),hi.data(),std::size_t(count));','if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}\n                up[c].process(in.data(),hi.data(),std::size_t(count));')
s=s.replace('std::array<Path,3> paths;', 'std::array<Path,6> paths;')
s=s.replace('int mode=0,previous=0,requested=0,remaining=0,writeOffset=0;', 'int mode=0,previous=0,requested=0,remaining=0,writeOffset=0,ceiling=0;')
s=s.replace('if(requested==0){safeFrames=0;return;}', 'if(ceiling==0){requested=0;safeFrames=0;return;}')
s=s.replace('requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:3;', 'requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?ceiling+3:ceiling;')
s=s.replace('if(!linear&&(mode==1||mode==2)){', 'if(!linear&&mode>=4){')
s=s.replace('remaining&&previous==3','remaining&&previous==ceiling').replace('if(!highPathIsLive)warm(3);','if(!highPathIsLive)warm(ceiling);').replace('mode=previous=3;remaining=0;', 'mode=previous=ceiling;remaining=0;')
s=s.replace('for(int i=0;i<3;++i){paths[std::size_t(i)].configure(2<<i);', 'for(int i=0;i<6;++i){paths[std::size_t(i)].linearOnly=i>=3;paths[std::size_t(i)].configure(2<<(i%3));')
s=s.replace('mode=previous=requested=initial;', 'mode=previous=requested=ceiling=initial;')
s=s.replace('if(initial)mode=previous=3;', 'if(initial)mode=previous=initial;')
s=s.replace('p.up[c].storageBytes()+p.down[c].storageBytes()', 'p.up[c].storageBytes()+p.down[c].storageBytes()+p.fused[c].storageBytes()')
s=s.replace('requested=std::clamp(selected,0,3);writeOffset=0;', 'ceiling=requested=std::clamp(selected,0,3);writeOffset=0;')
s=s.replace('selectedFrames[std::size_t(mode)]+=','selectedFrames[std::size_t(mode>3?mode-3:mode)]+=')
h.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
# Shared Float32 proposal retained unchanged; no plugin-local generic FIR added.
shutil.copy('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-near1x-round2/agents/001/dsp-lab.patch',HERE/'dsp-lab.patch')
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text());commands=[]
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1']
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+flags+['-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for policy in ('2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,128,controls,policy)
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,128,controls,policy)
  rows.append({'workload':name,'ceiling':policy,'metrics':study.score(ref,y,48000),'trace':tr,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
extra=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for policy in ('1x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,128,controls,policy)
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,128,controls,policy)
  extra.append({'workload':name,'factor':policy,'metrics':study.score(ref,y,48000),'trace':tr,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
write_json(HERE/'result.json',{'worker_id':'048','question':'Distinct linear/nonlinear routes for all ceilings','kind':'experiment','status':'implemented_and_tested','method':'NativeAppleARM64 fullSDKwrapper001F32 with6distinctPath instances: nonlinear2/4/8 and fusedlinear2/4/8. Existinghistorycertificate/hold/fade/replay preserved, fastnonlinearupshift always selectedceiling. Reuses privateDSPLabFirF32; fusedcoefficients are Fatstacktopology-specific convolution of roundedup/down filters. Legacy1x/mode0 unchanged.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc)},'scalar_results':{'cases':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows),'manual_off_exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in extra),'manual_off_cases':len(extra)},'cases':rows,'manual_off_cases':extra,'route_ids':{'0':'legacy1x','1':'nonlinear2x','2':'nonlinear4x','3':'nonlinear8x','4':'fused2x','5':'fused4x','6':'fused8x'},'hashes':{'source_base':sha256(Path('/private/tmp/fatstack-r2-001/src/LimiterIsland.h')),'candidate_header':sha256(h),'source_wrapper':sha256(stage/'Fatstack.cpp'),'auto_binary':sha256(OUT/'auto.dylib'),'manual_binary':sha256(OUT/'manual.dylib'),'shared_header':sha256(inc/'dsp_lab/runtime_fir_f32.hpp'),'recipe':sha256(Path(__file__))},'conclusion':'Fullwrapper rendered allceilings against samefactorfixed001; failures retained. NoCPUbenefit yet established.','limits':['No versionedlegacygraph dispatch integration; task049 required.','No independentreference fidelityover1x, listening,hardwareorCPUqualification.','Existing counters map fused/nonlinear routes tofactor; do not count allhiddenwork/replay.','Bounded48k128callback fourworkloadcohort; nonexactFloatfusion declared.','Ceiling automation across already-live routes needs separate validation: old fading branch can retain previoushigherfactor during an explicitceilingchange. Staticceiling panels do not establish automationceilingbound.']})
print(json.dumps({'cases':len(rows),'passes':sum(r['metrics']['screen_pass'] for r in rows),'traces':[{'name':r['workload'],'ceiling':r['ceiling'],'trace':r['trace']} for r in rows]}))
