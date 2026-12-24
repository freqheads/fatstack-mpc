"""Symmetric full nonlinear F32 FIR whole-wrapper correctness; no clocks."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-024');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include';(inc/'dsp_lab').mkdir(parents=True,exist_ok=True)
shared_source=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy2(shared_source,inc/'dsp_lab/runtime_fir_f32.hpp')
# A private generic symmetry-specialized implementation retains ordinary taps otherwise.
p=inc/'dsp_lab/runtime_fir_f32.hpp'; original_header=p.read_text(); header=original_header.replace('unsigned stride_=1;','unsigned stride_=1;\n    bool symmetric_=false;')
header=header.replace('coeffs_=coeffs;state_.assign(extent,0.);maximum_=maximum;stride_=stride;', 'coeffs_=coeffs;state_.assign(extent,0.);maximum_=maximum;stride_=stride;\n        symmetric_=true; for(std::size_t k=0;k<coeffs.size()/2;++k) if(coeffs[k]!=coeffs[coeffs.size()-1-k]) symmetric_=false;')
mark='        std::size_t n=0;'
new="""        if(symmetric_) {
            const std::size_t half=coeffs_.size()/2;
            for(std::size_t n=0;n<outputs;++n) {
                const float* p=state_.data()+history+n*stride_;
                float value=0.f;
                for(std::size_t k=0;k<half;++k) {
                    const float pair=p[-static_cast<std::ptrdiff_t>(k)]+p[-static_cast<std::ptrdiff_t>(coeffs_.size()-1-k)];
                    value+=pair*coeffs_[k];
                }
                if(coeffs_.size()%2) value+=p[-static_cast<std::ptrdiff_t>(half)]*coeffs_[half];
                output[n]=value;
            }
            std::memmove(state_.data(),state_.data()+count,history*sizeof(float));
            return true;
        }
"""
assert mark in header;header=header.replace(mark,new+mark);p.write_text(header)
stage=OUT/'src';shutil.copytree(Path('/private/tmp/fatstack-r2-001/src'),stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';old=h.read_text()
(HERE/'candidate.patch').write_text('No Fatstack source modifications;001 Float32 wrapper selects same API from private shared include.\n')
doc=OUT/'dsp-lab/docs/api/runtime_fir_symmetric_f32.md';doc.parent.mkdir(parents=True,exist_ok=True)
doc.write_text('Symmetry-specialized FirF32 API retains001 signatures, reset/reserve/error/ownership/delay contracts. Configure detects exact mirrored coefficient equality. Processing uses float pair addition then multiply with ascending first-half accumulation, central tap last. Non-symmetric phase coefficients retain original001 ordered arithmetic. No processing allocations. This is intentional arithmetic regrouping, not bit equality. Full nonlinear interpolation phase0 and decimation exploit symmetry where actually present; not an assertion every polyphase branch is symmetric. Large finite pair sums may overflow before multiplying: normal-audio cohort only; unsafe universal finite-input promotion.\n')
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff(original_header.splitlines(True),header.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'))+''.join(difflib.unified_diff([],doc.read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/api/runtime_fir_symmetric_f32.md')))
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
result={'worker_id':'024','question':'Symmetric Float32 full nonlinear interpolation and decimation','kind':'experiment','status':'implemented_and_tested','method':'NativeAppleARM64 completeSDKwrapper001F32 with generic exact-coefficient-symmetry detection, Float pair sums and firsthalfMAC/central last. Non-symmetric polyphase branches original001. Full nonlinear clipping unchanged; contractionoff, nofit/normalization.','commands':commands,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc)},'hashes':{'recipe':sha256(Path(__file__)),'candidate_header':sha256(h),'shared_header':sha256(p),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'cases':len(rows),'vs001_screen_passes':sum(r['vs001']['screen_pass'] for r in rows),'original_screen_passes':sum(r['vs_original_double']['screen_pass'] for r in rows),'vs001_unequal_words':sum(r['vs001']['unequal_float_words'] for r in rows),'worst_original_peak_dbfs':max(r['vs_original_double']['residual_peak_dbfs'] for r in rows),'off_exact':all(r['vs_original_double']['unequal_float_words']==0 for r in rows if r['factor']=='1x')},'cases':rows,'conclusion':'Mixed precision runnable for later serial wholecallback timing; engineering screens are not exact preservation or independentfidelity proof.','limits':['NoCPUtiming/MPC/hardware/listening. Auto build prepared butnotrendered inthisboundedpackage.','Normal48k boundedsyntheticcontrols only; nofiniteextremes/automation/ratevalidation.','Noimproved003independentreference comparison; originalsamefilter/upstreamaliasbias remains.','Legacyversionedstate andnewceilings notintegrated here; rootownsfinalcomposition.','Private shared symmetry changes summation, not exact preservation. Large finite pair sums can overflow before coefficient multiplication; unqualified beyond normal-audio cohort.']}
result['method_contract']=doc.read_text();write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
