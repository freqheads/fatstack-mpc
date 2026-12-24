"""006 mixed double interpolation / Float32 decimation. No clocks."""
from pathlib import Path
import shutil,subprocess,sys,json,difflib,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-006');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=get_include()/'dsp_lab/runtime_fir.hpp'
header=base.read_text().replace('fir_detail','fir32_detail').replace('FirF64','FirF32').replace('double','float');(inc/'runtime_fir_f32.hpp').write_text(header)
doc=shared/'docs/api/runtime_fir_f32.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text((ROOT/'experiments/oversampling-near1x-round2/agents/001/dsp-lab.patch').read_text().split('--- /dev/null\n+++ b/docs/api/runtime_fir_f32.md\n')[1].split('--- /dev/null')[0] if False else '''# Existing Float32 FIR proposal reused\n\nFirF32/PolyphaseFirF32 are worker001 precision-specialized DSP Lab proposals. Newest-first Float32 coefficients/state/IO/accumulation, output stride consumes every input, configure/reserve/reset outside processing, no allocations in process. Existing validation/bounds/nonalias/ownership/error contracts mirror runtime_fir.hpp. Consumer006 combines existing PolyphaseFirF64 interpolation with FirF32 decimation and converts Float clip output explicitly before decimation. No new generic API. Example FirF32 f; f.configure({1.f},4); float x[1]={.5f},y[1]; f.process(x,y,1); //y=.5f.\n''')
test=shared/'tests/cpp/fir_f32.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text('''#include <dsp_lab/runtime_fir_f32.hpp>\n#include <dsp_lab/runtime_fir.hpp>\n#include <cassert>\nint main(){dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> u;u.configure({1.,0.},2,4);double x[]={1,2,3,4},z[8];assert(u.process(x,z,4));dsp_lab::runtime::FirF32 d;d.configure({1.f},8,2);float f[8],y[4];for(int i=0;i<8;i++)f[i]=float(z[i]);assert(d.process(f,y,8));for(int i=0;i<4;i++)assert(y[i]==x[i]);d.reset();u.reset();assert(!d.process(f,y,7));}\n''')
patch=''
for p in [inc/'runtime_fir_f32.hpp',doc,test]:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+p.relative_to(shared).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
stage=OUT/'src';shutil.copytree(ROOT/'mpc-skin/plugins/Fatstack/src',stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';original=h.read_text();s=original
begin=s.index('#if FATSTACK_FIR_BACKEND == 2');end=s.index('#include <array>',begin);s=s[:begin]+'#include <dsp_lab/runtime_fir_f32.hpp>\n#include <dsp_lab/runtime_fir.hpp>\n'+s[end:]
begin=s.index('#if FATSTACK_FIR_BACKEND == 2');end=s.index('    struct Frame',begin);s=s[:begin]+'    using Kernel=dsp_lab::runtime::FirF64;\n'+s[end:]
s=s.replace('std::array<Kernel,2> down;','std::array<dsp_lab::runtime::FirF32,2> down;').replace('std::array<std::array<double,64>,2> output','std::array<std::array<float,64>,2> output')
s=s.replace('for(int c=0;c<2;++c){up[c].configure(interpolation,unsigned(f),64);down[c].configure(taps,std::size_t(64*f),unsigned(f));}','std::vector<float> down32(taps.begin(),taps.end());\n            for(int c=0;c<2;++c){up[c].configure(interpolation,unsigned(f),64);down[c].configure(down32,std::size_t(64*f),unsigned(f));}')
s=s.replace('std::array<double,64> in{};std::array<double,512> hi{};','std::array<double,64> in{};std::array<double,512> hi{};std::array<float,512> clipped{};')
s=s.replace('hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);','clipped[n*factor+phase]=fatstackDynamics::softClip(x,knee);').replace('down[c].process(hi.data(),output[c].data()','down[c].process(clipped.data(),output[c].data()')
assert 'clipped[n*factor+phase]' in s and 'down32' in s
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
 for policy in ('1x','2x','4x','8x'):
  y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,policy)
  refs={}
  for label,plugin in [('original',Path('/private/tmp/fatstack-stable-island-final/island.dylib')),('001',Path('/private/tmp/fatstack-r2-001/manual.dylib'))]:
   ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,48000,37,controls,policy);refs[label]=study.score(ref,y,48000)
  rows.append({'workload':name,'factor':policy,'block':37,'rate':48000,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'comparisons':refs,'trace':trace})
result={'worker_id':'006','question':'Double interpolation with Float32 decimation following Float clipping','kind':'experiment','status':'implemented_and_tested','method':'Full nativeAppleARM64 SDKwrapper. Doublecoeff/state/accumulator interpolation using existing sharedFirF64; only decimation Floatcoeff/state/MAC using private001FirF32proposal. Same FloatsoftClip, core, controls, latency and contraction-offflags. Complete stereo records nofitting.','commands':commands,'source_hashes':{'baseline_header':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'candidate_header':sha256(h),'shared_f32':sha256(inc/'runtime_fir_f32.hpp'),'shared_f64':sha256(base),'recipe':sha256(Path(__file__))},'binary_hashes':{n:sha256(OUT/(n+'.dylib')) for n in ['manual','auto']},'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc.parent)},'scalar_results':{'cases':len(rows),'screens_vs_original':sum(r['comparisons']['original']['screen_pass'] for r in rows),'screens_vs_001':sum(r['comparisons']['001']['screen_pass'] for r in rows),'worst_peak_vs_original_dbfs':max(r['comparisons']['original']['residual_peak_dbfs'] for r in rows),'worst_peak_vs_001_dbfs':max(r['comparisons']['001']['residual_peak_dbfs'] for r in rows),'off_exact':all(r['comparisons']['original']['unequal_float_words']==0 for r in rows if r['factor']=='1x')},'cases':rows,'conclusion':'Precision placement can be isolated in actualwrapper; engineering screens are not exact numerical preservation or independent fidelity proof.','limits':['No CPUtimings/near1xclaim, MPC/hardware/listening.','Auto binary built but Auto transition output not rendered here; versionedstate/ceilings notintegrated.','Bounded48kblock37synthetic4workloadcohort; extremefinite/nonfinite/automation/ratechanges notqualified.','Originalsame-topology reference retains passband/upstreamaliasbias; no003independentconstantkneeref/fullwrapperfidelityupgrade claim.','Private sharedF32API reuse needs fullsuite/packaging/publishedpinreview.']}
result['scalar_results']['unequal_words_vs_original']=sum(i['comparisons']['original']['unequal_float_words'] for i in rows)
result['scalar_results']['unequal_words_vs_001']=sum(i['comparisons']['001']['unequal_float_words'] for i in rows)
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
