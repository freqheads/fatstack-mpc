"""Mixed F32 interpolation/F64 decimation complete-wrapper correctness; no clocks."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-005');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include';(inc/'dsp_lab').mkdir(parents=True,exist_ok=True)
shared_source=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy2(shared_source,inc/'dsp_lab/runtime_fir_f32.hpp')
# Reuse shared FIR APIs unchanged; only Fatstack's precision placement/composition changes.
stage=OUT/'src';shutil.copytree(Path('/private/tmp/fatstack-r2-001/src'),stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';old=h.read_text();s=old.replace('#include <dsp_lab/runtime_fir_f32.hpp>','#include <dsp_lab/runtime_fir_f32.hpp>\n#include <dsp_lab/runtime_fir.hpp>')
s=s.replace('std::array<Kernel,2> down;', 'std::array<dsp_lab::runtime::FirF64,2> down;')
s=s.replace('std::array<std::array<float,64>,2> output{};','std::array<std::array<double,64>,2> output{};')
s=s.replace('std::vector<float> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());','std::vector<float> up32(interpolation.begin(),interpolation.end());')
s=s.replace('down[c].configure(down32,','down[c].configure(taps,')
s=s.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','std::array<double,512> hi64{};\n                for(int i=0;i<count*factor;++i)hi64[i]=hi[i];\n                down[c].process(hi64.data(),output[c].data(),std::size_t(count*factor));')
assert s!=old and 'hi64.data()' in s;h.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(HERE/'API.md').write_text('Uses unchanged private DSP Lab FirF32/PolyphaseFirF32 from001 and pinned FirF64. Units/sample order/reset/reserve/allocation/error/latency contracts are inherited, not duplicated. Float32 interpolator coefficients/history/MAC/output; original double decimator coefficients/history/MAC/output; clipper Float arithmetic and controls unchanged. Float high-rate output is losslessly widened to double in stack scratch before decimation. Processing allocates no heap. Fatstack owns composition/filter coefficients and32-frame delay. No new shared mechanism/API is introduced. Reconstruct001 first; this recipe copies its shared proposal unchanged.\n')
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands=[]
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
result={'worker_id':'005','question':'Float32 interpolator with original double decimator full nonlinear wrapper','kind':'experiment','status':'implemented_and_tested','method':'Native AppleARM64 whole SDK wrapper; complete stereo records inclstartup/tails, nofitting. Float32 upsampling unchanged001; clippedFloat output losslessly widened to originaldoublecoeff/state/MAC decimator. Strict contractionoff, originalcore/legacyclipping unchanged. No new generic API; reuses private001FirF32 andpinnedFirF64.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc)},'hashes':{'recipe':sha256(Path(__file__)),'candidate_header':sha256(h),'shared_f32_header':sha256(inc/'dsp_lab/runtime_fir_f32.hpp'),'shared_f64_header':sha256(get_include()/'dsp_lab/runtime_fir.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'cases':len(rows),'vs001_screen_passes':sum(r['vs001']['screen_pass'] for r in rows),'original_screen_passes':sum(r['vs_original_double']['screen_pass'] for r in rows),'vs001_unequal_words':sum(r['vs001']['unequal_float_words'] for r in rows),'worst_original_peak_dbfs':max(r['vs_original_double']['residual_peak_dbfs'] for r in rows),'off_exact':all(r['vs_original_double']['unequal_float_words']==0 for r in rows if r['factor']=='1x')},'cases':rows,'conclusion':'Mixed precision runnable for later serial wholecallback timing; engineering screens are not exact preservation or independentfidelity proof.','limits':['NoCPUtiming/MPC/hardware/listening. Auto build prepared butnotrendered inthisboundedpackage.','Normal48k boundedsyntheticcontrols only; nofiniteextremes/automation/ratevalidation.','Noimproved003independentreference comparison; originalsamefilter/upstreamaliasbias remains.','Legacyversionedstate andnewceilings notintegrated here; rootownsfinalcomposition.','Private001sharedAPI inherits unresolvedfullsuite/package/publishedpin acceptance.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
