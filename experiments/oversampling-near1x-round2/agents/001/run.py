"""Full nonlinear Float32 FIR experiment; no clocks or production changes."""
from pathlib import Path
import shutil, subprocess, sys, json, difflib, importlib.util
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r2-001');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=get_include()/'dsp_lab/runtime_fir.hpp'
header=base.read_text().replace('fir_detail','fir32_detail').replace('FirF64','FirF32').replace('double','float')
(inc/'runtime_fir_f32.hpp').write_text(header)
docs=shared/'docs/api/runtime_fir_f32.md';docs.parent.mkdir(parents=True,exist_ok=True)
docs.write_text('''# Float32 FIR proposal\n\nFirF32 and PolyphaseFirF32 retain the existing FirF64/PolyphaseFirF64 contracts,\ncoefficient order, phase order, stride and no-allocation processing, with float\ncoefficients/state/IO/accumulators. Configuration/reserve/reset are setup calls.\nExplicit coefficient scaling remains caller-owned. Requires C++17; strict FP\ncontraction is caller policy. Inputs/output disjoint for polyphase; FIR accepts\ninput/output alias via internal staging. Invalid process dimensions/null/alias\nreturn false without processing. Bounds/configuration exceptions match existing\nFIR helper with a float storage overflow bound. StorageBytes includes kernel\nowned coefficient/state capacities and polyphase scratch; not object size.\nGeneric implementation is a precision-specialized shared proposal; no consumer\npin, published API index, full suite or packaging acceptance is claimed.\n\nExample: FirF32 f; f.configure(std::vector<float>{1.f},64); float x[1]={.5f},\ny[1]; f.process(x,y,1); produces .5f with zero delay for identity taps.\n''')
test=shared/'tests/cpp/fir_f32.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text('''#include <dsp_lab/runtime_fir_f32.hpp>\n#include <cassert>\n#include <vector>\n+int main(){using namespace dsp_lab::runtime; FirF32 f;f.configure({1.f},4);float x[]={1,2,3,4},y[8]={};assert(f.process(x,y,4));for(int i=0;i<4;++i)assert(y[i]==x[i]);assert(!f.process(x,y,5));f.reset();f.configure({1.f,.5f},4);assert(f.process(x,y,4));assert(y[0]==1&&y[1]==2.5f&&y[3]==5.5f);f.reset();float z[4]={};assert(f.process(z,y,4));for(int i=0;i<4;++i)assert(y[i]==0);PolyphaseFirF32<FirF32> p;p.configure({1.f,2.f},2,4);assert(p.process(x,y,4));for(int i=0;i<4;++i){assert(y[2*i]==x[i]);assert(y[2*i+1]==2*x[i]);}assert(!p.process(x,x,4));p.reset();assert(p.process(z,y,4));for(float v:y)assert(v==0);FirF32 d;d.configure({1.f},4,2);assert(d.process(x,y,4));assert(y[0]==1&&y[1]==3);assert(!d.process(x,y,3));}\n'''.replace('\n+','\n'))
patch=''
for p in (inc/'runtime_fir_f32.hpp',docs,test):patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+p.relative_to(shared).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
stage=OUT/'src';shutil.copytree(ROOT/'mpc-skin/plugins/Fatstack/src',stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';original=h.read_text();s=original
begin=s.index('#if FATSTACK_FIR_BACKEND == 2');end=s.index('#include <array>',begin)
s=s[:begin]+'#include <dsp_lab/runtime_fir_f32.hpp>\n'+s[end:]
begin=s.index('#if FATSTACK_FIR_BACKEND == 2');end=s.index('    struct Frame',begin)
s=s[:begin]+'    using Kernel=dsp_lab::runtime::FirF32;\n'+s[end:]
s=s.replace('PolyphaseFirF64','PolyphaseFirF32').replace('std::array<std::array<double,64>,2> output','std::array<std::array<float,64>,2> output')
s=s.replace('std::array<double,64> in{};std::array<double,512> hi{};','std::array<float,64> in{};std::array<float,512> hi{};')
s=s.replace('for(int c=0;c<2;++c){up[c].configure(interpolation,unsigned(f),64);down[c].configure(taps,std::size_t(64*f),unsigned(f));}', 'std::vector<float> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());\n            for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);down[c].configure(down32,std::size_t(64*f),unsigned(f));}')
s=s.replace('interpolationL1=1;\n            for(int phase=', 'for(auto& tap:interpolation)tap=double(float(tap));\n            interpolationL1=1;\n            for(int phase=')
h.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands=[common+[str(test),'-o',str(OUT/'contracts')]];subprocess.run(commands[-1],check=True,capture_output=True);subprocess.run([str(OUT/'contracts')],check=True)
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe002',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for block in (37,511):
  for policy in ('2x','4x','8x'):
   ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')),x,48000,block,controls,policy)
   y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,block,controls,policy)
   rows.append({'workload':name,'rate':48000,'block':block,'factor':policy,'controls':controls,'metrics':study.score(ref,y,48000),'trace':trace,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest()})
result={'worker_id':'001','question':'Full nonlinear Float32 interpolation/decimation, not fused-only precision','kind':'experiment','status':'implemented_and_tested','method':'Private shared FirF32/PolyphaseFirF32 float coefficients,state,IO,accumulation. Canonical core and clipper arithmetic unchanged. Whole SDK-wrapper manual/Auto libraries; strict contraction-off native AppleARM64. Legacy full-core CMSIS remainsdouble; only experimental island paths use Float32.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc.parent)},'hashes':{'source':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'candidate_header':sha256(h),'shared_header':sha256(inc/'runtime_fir_f32.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib'),'recipe':sha256(Path(__file__))},'scalar_results':{'cases':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows),'unequal_float_words':sum(r['metrics']['unequal_float_words'] for r in rows)},'cases':rows,'limits':['No CPU timings/hardware/listening or near1x claim. Root must time complete callback.','Scalar Float32 kernels; no CMSISFloat32/NEON qualification. Wrapper IO/scratch some remaindouble outsideisland.','Auto retains old2x/8x behavior, not integrated adaptiveceiling/state prototype.','Bounded48k syntheticcohort, no128x improvement proof; oldsame-topology reference has filter/upstreamalias bias.','Private shared proposal needs full-suite/API-index/package/published-pin acceptance. Float32 results intentionally nonexact; no production changes.'],'conclusions':[]}
extra=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000);block=128;ys={};traces={}
 for key,plugin,policy in [('f32',OUT/'manual.dylib','8x'),('auto',OUT/'auto.dylib','8x'),('fixed8',Path('/private/tmp/fatstack-stable-island-final/island.dylib'),'8x'),('fixed1',Path('/private/tmp/fatstack-stable-island-final/island.dylib'),'1x'),('f32off',OUT/'manual.dylib','1x'),('ref64',Path('/private/tmp/fatstack-swarm-005/64.dylib'),'8x'),('ref128',Path('/private/tmp/fatstack-swarm-005/128.dylib'),'8x')]:
  ys[key],traces[key]=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,48000,block,controls,policy)
 extra.append({'workload':name,'block':128,'f32_vs_fixed8':study.score(ys['fixed8'],ys['f32'],48000),'auto_vs_fixed8':study.score(ys['fixed8'],ys['auto'],48000),'off_vs_fixed1':study.score(ys['fixed1'],ys['f32off'],48000),'f32_vs_reference128':study.score(ys['ref128'],ys['f32'],48000),'fixed1_vs_reference128':study.score(ys['ref128'],ys['fixed1'],48000),'reference64_vs128':study.score(ys['ref128'],ys['ref64'],48000),'auto_trace':traces['auto']})
result['high_reference_and_auto_cases']=extra
result['scalar_results']['auto_screen_passes']=sum(r['auto_vs_fixed8']['screen_pass'] for r in extra)
result['scalar_results']['reference_convergence_passes']=sum(r['reference64_vs128']['screen_pass'] for r in extra)
result['scalar_results']['off_exact_words']=sum(r['off_vs_fixed1']['float_words'] for r in extra if r['off_vs_fixed1']['unequal_float_words']==0)
result['limits'].append('Float input/state range extremes, overflow and nonfinite handling beyond bounded normal-audio inputs not qualified.')
result['conclusions']=[f"{result['scalar_results']['screen_passes']}/{len(rows)} complete-record preservation screens pass; full nonlinear paths are runnable for serial CPU study.",f"Auto{result['scalar_results']['auto_screen_passes']}/4 preserves8x within screens; same-cohort64/128 convergence{result['scalar_results']['reference_convergence_passes']}/4, with prior shared-filter/upstream-alias limitations unchanged."]
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
