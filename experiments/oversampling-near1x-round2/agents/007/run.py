"""F32 coefficients and F64 state/MAC complete-wrapper correctness; no clocks."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-007');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include';(inc/'dsp_lab').mkdir(parents=True,exist_ok=True)
shared_source=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy2(shared_source,inc/'dsp_lab/runtime_fir_f32.hpp')
# Reuse shared FIR APIs unchanged; only Fatstack's precision placement/composition changes.
stage=OUT/'src';shutil.copytree(Path('/private/tmp/fatstack-r2-001/src'),stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';old=h.read_text();s=old.replace('runtime_fir_f32.hpp','runtime_fir.hpp').replace('FirF32','FirF64').replace('PolyphaseFirF32','PolyphaseFirF64')
s=s.replace('std::array<std::array<float,64>,2> output{};','std::array<std::array<double,64>,2> output{};')
s=s.replace('std::array<float,64> in{};std::array<float,512> hi{};','std::array<double,64> in{};std::array<double,512> hi{};')
s=s.replace('std::vector<float> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());','for(auto& tap:taps)tap=double(float(tap));\n            std::vector<double> up32(interpolation.begin(),interpolation.end()),down32(taps.begin(),taps.end());')
assert s!=old and 'FirF32' not in s;h.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(HERE/'API.md').write_text('Uses pinned DSP Lab FirF64/PolyphaseFirF64 unchanged. Float32 coefficient rounding is explicit Fatstack filter-design policy: double(float(coefficient)); FIR state, inputs, accumulation and outputs are double; high-rate clipper still receives Float and returns Float. Original001 interpolation coefficients already rounded Float; decimator coefficients now also rounded. Same tap order, strict contraction-off, resets and32-frame delay. No new generic API/kernel; no shared-code patch needed. Configure/reserve allocations outside processing. Generic contracts inherited pinned runtime FIR API.\n')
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
result={'worker_id':'007','question':'Float32 coefficients but double state and MAC across nonlinear resampling','kind':'experiment','status':'implemented_and_tested','method':'Native AppleARM64 whole SDK wrapper; complete stereo records inclstartup/tails, nofitting. All up/down coefficients explicitly Float-rounded then losslessly widened; double history/input/MAC throughout up/down, Float high-rate clipper unchanged. Strict contractionoff, originalcore/legacyclipping unchanged. No new generic API; reuses pinnedFirF64/PolyphaseFirF64.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc)},'hashes':{'recipe':sha256(Path(__file__)),'candidate_header':sha256(h),'shared_f64_header':sha256(get_include()/'dsp_lab/runtime_fir.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'cases':len(rows),'vs001_screen_passes':sum(r['vs001']['screen_pass'] for r in rows),'original_screen_passes':sum(r['vs_original_double']['screen_pass'] for r in rows),'vs001_unequal_words':sum(r['vs001']['unequal_float_words'] for r in rows),'worst_original_peak_dbfs':max(r['vs_original_double']['residual_peak_dbfs'] for r in rows),'off_exact':all(r['vs_original_double']['unequal_float_words']==0 for r in rows if r['factor']=='1x')},'cases':rows,'conclusion':'Mixed precision runnable for later serial wholecallback timing; engineering screens are not exact preservation or independentfidelity proof.','limits':['NoCPUtiming/MPC/hardware/listening. Auto build prepared butnotrendered inthisboundedpackage.','Normal48k boundedsyntheticcontrols only; nofiniteextremes/automation/ratevalidation.','Noimproved003independentreference comparison; originalsamefilter/upstreamaliasbias remains.','Legacyversionedstate andnewceilings notintegrated here; rootownsfinalcomposition.','No new shared API; existing pinned FIR contracts reused. Coefficient rounding intentionally changes Float outputs and is not exact preservation.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
