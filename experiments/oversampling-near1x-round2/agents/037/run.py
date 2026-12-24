"""Private rational high-rate-only tanh prototype; no clocks."""
from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-037');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',inc)
header='#pragma once\n#include <cmath>\nnamespace dsp_lab::runtime {\n// Dimensionless signed input; caller retains the sound-specific knee mapping.\ninline float tanhReducedFloat(float x) noexcept {\n if (std::isnan(x)) return x;\n const float a=std::abs(x);\n if (a<0x1p-12f) return x; // preserve tiny/subnormal signed words\n if (a>=10.f) return std::copysign(1.f,x);\n const float q=a*.25f,z=q*q;\n const float numerator=std::fma(z,std::fma(z,378.f+z,17325.f),135135.f);\n const float denominator=std::fma(z,std::fma(z,std::fma(28.f,z,3150.f),62370.f),135135.f);\n float t=q*numerator/denominator;\n t=(2.f*t)/std::fma(t,t,1.f);\n t=(2.f*t)/std::fma(t,t,1.f);\n return std::copysign(t,x);\n}\n}\n'
(inc/'runtime_tanh_reduced.hpp').write_text(header)
doc=shared/'docs/api/runtime_tanh_reduced.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('# Reduced-range Float tanh experiment\n`tanhReducedFloat(float x) noexcept`: dimensionless signed Float -> Float. For |x|<2^-12 return x preserving tiny/subnormal/signedzero; NaN returns originalNaN, infinity and |x|>=10 return signed1. Otherwise a/4 feeds Pade7/6 and two double-angle reconstructions. Explicit std::fma in rational/double-angle denominator, other multiplies/divides separately rounded. No state/allocation/latency. Caller supplies sound-specific knee and finite-input containment. No std::tanh fallback in processing. Constants mathematical Pade coefficients; no copied external code. Error measurements are sampled native-only, not formal all-domain bounds. Plateaus require platform qualification (010/016), ARM32 not established. Example tanhReducedFloat(0.f)==0.f. Full package/suite not accepted.\n')
test=shared/'tests/cpp/rational.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text('''#include <dsp_lab/runtime_tanh_reduced.hpp>
#include <cstdio>
#include <algorithm>
int main(){float worst=0,where=0;unsigned neq=0;for(unsigned i=0;i<=1000000;++i){float x=20.f*i/1000000.f-10.f;float a=dsp_lab::runtime::tanhReducedFloat(x),b=std::tanh(x);float e=std::abs(a-b);if(e>worst){worst=e;where=x;}neq+=a!=b;}printf("{\\\"max_abs_error\\\":%.12g,\\\"at_x\\\":%.9g,\\\"unequal\\\":%u}\\n",worst,where,neq);}
'''.replace('\\\"','\\"').replace('\\n','\n'))
# Rewrite simple C++ test safely.
test.write_text('#include <dsp_lab/runtime_tanh_reduced.hpp>\n#include <cstdio>\nint main(){float worst=0,where=0;unsigned neq=0;for(unsigned i=0;i<=1000000;++i){float x=20.f*i/1000000.f-10.f;float a=dsp_lab::runtime::tanhReducedFloat(x),b=std::tanh(x);float e=std::abs(a-b);if(e>worst){worst=e;where=x;}neq+=a!=b;}printf("%.12g %.9g %u\\n",worst,where,neq);}\n')
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';old=h.read_text();s=old.replace('#include <array>','#include <dsp_lab/runtime_tanh_reduced.hpp>\n#include <array>')
# Duplicate sound-specific mapping only in thin adapter; commoncore and original shared softClip stay intact.
needle='hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);'
replacement='''float bounded=dsp_lab::runtime::finiteSaturate(x);
                        float k=std::isfinite(knee)?std::clamp(knee,0.f,1.f):1.f;
                        float value=bounded;
                        if(!(std::abs(bounded)<k)){
                            float span=1.f-k;
                            if(!(span>0.f)) value=std::clamp(bounded,-1.f,1.f);
                            else {float above=(std::abs(bounded)-k)/span;
                                value=std::copysign(std::fma(dsp_lab::runtime::tanhReducedFloat(above),span,k),bounded);}
                        }
                        hi[n*factor+phase]=value;'''
assert needle in s;s=s.replace(needle,replacement);h.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(shared)))) for p in [inc/'runtime_tanh_reduced.hpp',doc,test]))
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands=[common+[str(test),'-o',str(OUT/'primitive')]];subprocess.run(commands[-1],check=True,capture_output=True);primitive=subprocess.check_output([str(OUT/'primitive')],text=True).split()
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for policy in ('1x','2x','4x','8x'):
  r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,128,controls,policy)
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,128,controls,policy)
  rows.append({'workload':name,'factor':policy,'metrics':study.score(r,y,48000),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
result={'worker_id':'037','question':'Quarter-range Float/FMA Pade plus two double-angle reconstructions only in high-rate island','kind':'experiment','status':'implemented_and_tested','method':'Private shared quarter-range Pade, two FMA double-angle reconstructions, tiny passthrough and signed plateau>=10; no stdtanh fallback. Fullwrapper composed with001Float32, strict contraction-off AppleARM64, fulloriginal stereo records48k block128. No changed target; unchanged engineering screens.','commands':commands,'primitive':{'samples':1000001,'max_abs_error':float(primitive[0]),'at_x':float(primitive[1]),'unequal':int(primitive[2]),'scope':'signed[-10,10] sampled observed error, not rigorous interval proof'},'scalar_results':{'cases':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'off_exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows if r['factor']=='1x'),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows)},'cases':rows,'hashes':{'candidate':sha256(h),'primitive_header':sha256(inc/'runtime_tanh_reduced.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib'),'recipe':sha256(Path(__file__))},'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'stage':str(stage),'shared_include':str(inc.parent)},'conclusion':'Runnable fullwrapper reduced-range highrate-only approximation; no stdtanh fallback, actual totalCPU remains unmeasured.','limits':['NoCPU timings, actualMPC or listening.','Native boundedcohort only; primitive sampled not certified interval bound.','Independent003reference128frame/constantknee not integrated here;001prior sharedreference limits persist.','Auto existing2/8controller not new integratedceilings/state.','Commoncore legacy1x unchanged; fullversionedgraph compatibility separately pending.','Private shared proposal package/fullsuite/publishedpin acceptance pending.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
