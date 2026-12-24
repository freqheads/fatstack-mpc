"""Private local Taylor high-rate-only tanh prototype; no clocks."""
from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-013');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',inc)
header='''#pragma once
#include <cmath>
namespace dsp_lab::runtime {
// Dimensionless real Taylor degree7 only on |x|<=1/4; libm outside.
inline float tanhTaylorBounded(float x) noexcept {
 if (!(std::abs(x)<=.25f)) return std::tanh(x);
 const float z=x*x;
 return x*(1.f+z*(-1.f/3.f+z*(2.f/15.f-z*(17.f/315.f))));
}
}
'''
(inc/'runtime_tanh_taylor.hpp').write_text(header)
doc=shared/'docs/api/runtime_tanh_taylor.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# Bounded local Taylor tanh experiment
`tanhTaylorBounded(float x) noexcept`: dimensionless signed argument; degree7 Maclaurin on |x|<=1/4, `std::tanh` fallback otherwise (including NaN/Inf). Odd polynomial x-x^3/3+2x^5/15-17x^7/315. No state/allocation/latency. Separate Float multiply/add, contraction off. Standalone primitive, high-rate island integration only; commoncore/legacy unchanged.
Real remainder: define P0(t)=t, P(n+1)(t)=(1-t^2)P'n(t), so tanh^(9)(x)=P9(tanh(x)). Degree8 Taylor has identical polynomial (eighth derivative at0 zero). On |x|<=1/4, |tanh(x)|<=1/4, giving M9 <=sum_j |P9_j|*(1/4)^j, and |R8|<=M9*|x|^9/9!. See bound.json for exact rational coefficients and computed certificate. Conservative Float evaluation bound uses gamma20*sum(abs(terms)) plus1e-42 absolute underflow allowance, assuming round-to-nearest IEEE binary32 and contraction-off; this is deliberately loose. Libm fallback outside interval is unchanged; no universal libm error proof. Example assert(tanhTaylorBounded(0.f)==0.f).
No whole-plugin CPU claim; private proposal needs package/full-suite review.
''')
test=shared/'tests/cpp/rational.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text('''#include <dsp_lab/runtime_tanh_taylor.hpp>
#include <cstdio>
#include <algorithm>
int main(){float worst=0,where=0;unsigned neq=0;for(unsigned i=0;i<=1000000;++i){float x=-.25f+.5f*i/1000000.f;float a=dsp_lab::runtime::tanhTaylorBounded(x),b=std::tanh(x);float e=std::abs(a-b);if(e>worst){worst=e;where=x;}neq+=a!=b;}printf("{\\\"max_abs_error\\\":%.12g,\\\"at_x\\\":%.9g,\\\"unequal\\\":%u}\\n",worst,where,neq);}
'''.replace('\\\"','\\"').replace('\\n','\n'))
# Rewrite simple C++ test safely.
test.write_text('#include <dsp_lab/runtime_tanh_taylor.hpp>\n#include <cstdio>\nint main(){float worst=0,where=0;unsigned neq=0;for(unsigned i=0;i<=1000000;++i){float x=-.25f+.5f*i/1000000.f;float a=dsp_lab::runtime::tanhTaylorBounded(x),b=std::tanh(x);float e=std::abs(a-b);if(e>worst){worst=e;where=x;}neq+=a!=b;}printf("%.12g %.9g %u\\n",worst,where,neq);}\n')
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
h=stage/'LimiterIsland.h';old=h.read_text();s=old.replace('#include <array>','#include <dsp_lab/runtime_tanh_taylor.hpp>\n#include <array>')
# Duplicate sound-specific mapping only in thin adapter; commoncore and original shared softClip stay intact.
needle='hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);'
replacement='''float bounded=dsp_lab::runtime::finiteSaturate(x);
                        float k=std::isfinite(knee)?std::clamp(knee,0.f,1.f):1.f;
                        float value=bounded;
                        if(!(std::abs(bounded)<k)){
                            float span=1.f-k;
                            if(!(span>0.f)) value=std::clamp(bounded,-1.f,1.f);
                            else {float above=(std::abs(bounded)-k)/span;
                                value=std::copysign(std::fma(dsp_lab::runtime::tanhTaylorBounded(above),span,k),bounded);}
                        }
                        hi[n*factor+phase]=value;'''
assert needle in s;s=s.replace(needle,replacement);h.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(shared)))) for p in [inc/'runtime_tanh_taylor.hpp',doc,test]))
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
result={'worker_id':'013','question':'Local degree7 Taylor tanh with explicit derivative remainder only in highrate island','kind':'experiment','status':'implemented_and_tested','method':'Private shared Taylor on[-.25,.25]; exact std::tanh fallback outside. Fullwrapper composed with001Float32, strict contraction-off AppleARM64, fulloriginal stereo records48k block128. No changed target; unchanged engineering screens.','commands':commands,'primitive':{'samples':1000001,'max_abs_error':float(primitive[0]),'at_x':float(primitive[1]),'unequal':int(primitive[2]),'scope':'sampled bound, not rigorous interval proof'},'scalar_results':{'cases':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'off_exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows if r['factor']=='1x'),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows)},'cases':rows,'hashes':{'candidate':sha256(h),'primitive_header':sha256(inc/'runtime_tanh_taylor.hpp'),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib'),'recipe':sha256(Path(__file__))},'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'stage':str(stage),'shared_include':str(inc.parent)},'conclusion':'Runnable high-rate approximation candidate for root serialtotalCPU comparisons; sampled error small but no measured speed claim.','limits':['NoCPU timings, actualMPC or listening.','Analytic real remainder and conservative IEEE Float bound recorded separately; native tests do not prove every FP environment.','Independent003reference128frame/constantknee not integrated here;001prior sharedreference limits persist.','Auto existing2/8controller not new integratedceilings/state.','Commoncore legacy1x unchanged; fullversionedgraph compatibility separately pending.','Private shared proposal package/fullsuite/publishedpin acceptance pending.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
