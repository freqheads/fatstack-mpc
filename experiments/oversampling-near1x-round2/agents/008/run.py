"""Mixed F32 interpolation/F64 decimation complete-wrapper correctness; no clocks."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-008');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include';(inc/'dsp_lab').mkdir(parents=True,exist_ok=True)
shared_source=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy2(shared_source,inc/'dsp_lab/runtime_fir_f32.hpp')
# Private shared proposal: Float history/coefficients and explicit double products/MAC.
shared=inc/'dsp_lab/runtime_fir_f32.hpp'; original_shared=shared.read_text()
changed=original_shared.replace('float a=0,b=0,c=0,d=0;','double a=0,b=0,c=0,d=0;').replace('float value=0;','double value=0;')
changed=changed.replace('const float coefficient=coeffs_[k];','const double coefficient=coeffs_[k];')
changed=changed.replace('p[-static_cast<std::ptrdiff_t>(k)]*coeffs_[k]','double(p[-static_cast<std::ptrdiff_t>(k)])*double(coeffs_[k])')
shared.write_text(changed)
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff(original_shared.splitlines(True),changed.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')))
stage=OUT/'src';shutil.copytree(Path('/private/tmp/fatstack-r2-001/src'),stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h'
(HERE/'candidate.patch').write_text('')
(HERE/'API.md').write_text('Private DSP Lab proposal changes FirF32 accumulation only: coefficients/history/input/output remainFloat32, newest-first multiplication explicitly widened to double before product and ordered double sum, rounded once toFloat output. PolyphaseFirF32 unchanged. All001 units, bounds, configure/reserve/reset, disjointpolyphase input/output, noallocation process, errorhandling and latency contracts retained. Explicit ffp-contract=off. API signatures remain001compatible; not bit-exact001 promise. Fatstack32frame topology/control/core unchanged. Tests source private dsp-lab/tests/cpp/fir_acc64.cpp. No production pin or shared checkout changes.\n')
tests=OUT/'dsp-lab/tests/cpp';tests.mkdir(parents=True,exist_ok=True)
test=tests/'fir_acc64.cpp';test.write_text(r'''#include <dsp_lab/runtime_fir_f32.hpp>
#include <vector>
#include <cassert>
int main(){for(unsigned stride:{1u,2u,4u,8u})for(unsigned nt:{1u,3u,33u,65u,257u}){std::vector<float> c(nt),x(512),out(512);for(unsigned k=0;k<nt;++k)c[k]=float((int(k%7)-3)*.001);for(unsigned k=0;k<x.size();++k)x[k]=float((int(k%31)-15)*.017);dsp_lab::runtime::FirF32 f;f.configure(c,512,stride);assert(f.process(x.data(),out.data(),512));for(unsigned n=0;n<512/stride;++n){double y=0;for(unsigned k=0;k<nt;++k)if(k<=n*stride)y+=double(x[n*stride-k])*double(c[k]);assert(out[n]==float(y));}f.reset();assert(f.process(x.data(),out.data(),512));f.reserve(1024);assert(f.process(x.data(),out.data(),512));} }
''')
contractcmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),str(test),'-o',str(OUT/'contracts')]
subprocess.run(contractcmd,check=True,capture_output=True);subprocess.run([str(OUT/'contracts')],check=True)
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands=[contractcmd]
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000)
 for policy in ['1x','2x','4x','8x']:
  args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib');y,trace=study.render(args,x,48000,37,controls,policy)
  a,_=study.render(SimpleNamespace(output=args.output,plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,policy)
  original,_=study.render(SimpleNamespace(output=args.output,plugin=args.output/'island.dylib'),x,48000,37,controls,policy)
  rows.append({'workload':name,'factor':policy,'rate':48000,'block':37,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'vs001':study.score(a,y,48000),'vs_original_double':study.score(original,y,48000),'trace':trace})
result={'worker_id':'008','question':'Float32 history/coefficients with explicit double multiplication and accumulation full nonlinear wrapper','kind':'experiment','status':'implemented_and_tested','method':'Native AppleARM64 whole SDK wrapper; complete stereo records inclstartup/tails, nofitting. Both interpolation/decimation use Float32 coefficients, history, IO; double product and accumulation, once-rounded output.001 topology unchanged. Strict contractionoff, originalcore/legacyclipping unchanged. Private001-compatible shared kernel proposal changes arithmetic only.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc)},'hashes':{'recipe':sha256(Path(__file__)),'candidate_header':sha256(h),'shared_f32_header':sha256(inc/'dsp_lab/runtime_fir_f32.hpp'),'shared_f64_header':sha256(get_include()/'dsp_lab/runtime_fir.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'cases':len(rows),'vs001_screen_passes':sum(r['vs001']['screen_pass'] for r in rows),'original_screen_passes':sum(r['vs_original_double']['screen_pass'] for r in rows),'vs001_unequal_words':sum(r['vs001']['unequal_float_words'] for r in rows),'worst_original_peak_dbfs':max(r['vs_original_double']['residual_peak_dbfs'] for r in rows),'off_exact':all(r['vs_original_double']['unequal_float_words']==0 for r in rows if r['factor']=='1x')},'cases':rows,'conclusion':'Double accumulation isolates error against Float32 MAC and original double; notexactpreservation. Runnable for root serialcallback timing.','limits':['NoCPUtiming/MPC/hardware/listening. Auto build prepared butnotrendered inthisboundedpackage.','Normal48k boundedsyntheticcontrols only; nofiniteextremes/automation/ratevalidation.','Noimproved003independentreference comparison; originalsamefilter/upstreamaliasbias remains.','Legacyversionedstate andnewceilings notintegrated here; rootownsfinalcomposition.','Private001sharedAPI inherits unresolvedfullsuite/package/publishedpin acceptance.']}
result['scalar_results'].update(generic_contract_combinations=20,worst_vs001_peak_dbfs=max(r['vs001']['residual_peak_dbfs'] for r in rows),original_unequal_words=sum(r['vs_original_double']['unequal_float_words'] for r in rows))
result['hashes'].update(contract_source=sha256(test),contract_binary=sha256(OUT/'contracts'))
result['limits'].append('20 generic scalar contracts, not sanitizer/platform-wide proof. Coefficients/history/IO remainFloat32; accumulator-only change does not reproduce originaldoublearithmetic.')
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
