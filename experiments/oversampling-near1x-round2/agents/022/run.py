from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
from dsp_lab.cpp import get_include
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-022');OUT.mkdir(exist_ok=True)
S=OUT/'dsp-lab';inc=S/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy(base,inc/base.name)
header=r'''#pragma once
#include <dsp_lab/runtime_fir_f32.hpp>
#include <arm_neon.h>
namespace dsp_lab { namespace runtime {
// Lanes are consecutive polyphase outputs, never tap reductions or time samples.
// Supported factors are 2/4/8. Each phase retains newest-first separate mul/add.
template<class Kernel> class PolyphasePhaseNeonF32 {
 std::vector<float> coefficients_,state_; std::size_t maximum_=0,history_=0; unsigned factor_=0;
public:
 void configure(const std::vector<float>& c,unsigned f,std::size_t maximum){
  if((f!=2&&f!=4&&f!=8)||c.size()<f||!maximum||maximum>UINT32_MAX/f)throw std::invalid_argument("Phase SIMD requires factors2/4/8");
  history_=(c.size()+f-1)/f-1;fir32_detail::stateSize(history_+1,maximum,1);
  coefficients_=c;state_.assign(history_+maximum,0.f);factor_=f;maximum_=maximum;
 }
 void reserve(std::size_t maximum){if(maximum<=maximum_)return;fir32_detail::stateSize(history_+1,maximum,1);state_.resize(history_+maximum,0.f);maximum_=maximum;}
 void reset() noexcept {std::fill(state_.begin(),state_.end(),0.f);}
 std::size_t storageBytes()const noexcept{return sizeof(float)*(coefficients_.capacity()+state_.capacity());}
 bool process(const float*input,float*output,std::size_t count) noexcept {
  if(!factor_||count>maximum_)return false;if(!count)return true;if(!input||!output)return false;
  const auto a=reinterpret_cast<std::uintptr_t>(input),b=reinterpret_cast<std::uintptr_t>(output);
  if((a<=b&&b-a<count*sizeof(float))||(b<a&&a-b<count*factor_*sizeof(float)))return false;
  std::copy_n(input,count,state_.data()+history_);
  const auto full=coefficients_.size()/factor_,tail=coefficients_.size()%factor_;
  for(std::size_t n=0;n<count;++n){const float*p=state_.data()+history_+n;
   for(unsigned phase=0;phase<factor_;phase+=4){
    float32x4_t sum=vdupq_n_f32(0.f);
    for(std::size_t k=0;k<full;++k){
     const float*c=coefficients_.data()+k*factor_+phase;
     const float32x4_t cv=factor_==2?vcombine_f32(vld1_f32(c),vdup_n_f32(0.f)):vld1q_f32(c);
     sum=vaddq_f32(sum,vmulq_n_f32(cv,p[-static_cast<std::ptrdiff_t>(k)]));
    }
    float lanes[4];vst1q_f32(lanes,sum);
    const unsigned lanesCount=factor_==2?2:4;
    for(unsigned lane=0;lane<lanesCount;++lane){
     if(phase+lane<tail)lanes[lane]+=p[-static_cast<std::ptrdiff_t>(full)]*coefficients_[full*factor_+phase+lane];
     output[n*factor_+phase+lane]=lanes[lane];
    }
   }
  }
  std::memmove(state_.data(),state_.data()+count,history_*sizeof(float));return true;
 }
};
}}
'''
(inc/'runtime_polyphase_phase_neon_f32.hpp').write_text(header)
docs=S/'docs/api/runtime_polyphase_phase_neon_f32.md';docs.parent.mkdir(parents=True,exist_ok=True);docs.write_text('''# Phase-lane NEON polyphase Float32\n\n`PolyphasePhaseNeonF32<Kernel>` offers configure(coefficients,factor,maximum), reserve, reset, storageBytes, process(input,output,count). Kernel is an interface compatibility type, unused by this implementation. Supported factors2/4/8 only; newest-first coefficients interleaved by phase, output interleavedphase0..factor-1. Float state, coefficients and ordered MAC; separate NEON multiply/add requires contractionoff. Lanes are phases, unlike output-lane004 and vendor023. One shared input history replaces duplicated phase state/scratch. Count0 accepted, invalid factor/size throws; process null/alias/capacity rejects. State updates consume all input; configure/reset zero history, reserve preserves history. Setup allocates, process none; returned storage includes owned capacities only. No added delay beyond coefficient response. AArch64NEON; finite normal audio validation only, no universal NaN/signedzero/FP-environment equivalence.\n\nExample: PolyphasePhaseNeonF32<FirF32> p; p.configure({1.f,2.f},2,64); float x[1]={.5f},y[2]; p.process(x,y,1); gives {.5f,1.f}.\n''')
test=S/'tests/cpp/polyphase_phase_neon_f32.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text(r'''#include <dsp_lab/runtime_polyphase_phase_neon_f32.hpp>
#include <cassert>
#include <cstring>
#include <cmath>
int main(){using namespace dsp_lab::runtime;int cases=0;for(unsigned f:{2u,4u,8u})for(unsigned taps:{1u,2u,3u,8u,32u,33u}){
 std::vector<float> c(f*taps+1);for(unsigned i=0;i<c.size();++i)c[i]=float(int(i%7)-3)*.03125f;
 PolyphaseFirF32<FirF32>a;PolyphasePhaseNeonF32<FirF32>b;a.configure(c,f,37);b.configure(c,f,37);
 float x[73],ya[584],yb[584];for(unsigned i=0;i<73;++i)x[i]=std::sin(float(i)*.13f);
 for(int rep=0;rep<3;++rep){assert(a.process(x,ya,37)&&b.process(x,yb,37));assert(std::memcmp(ya,yb,37*f*sizeof(float))==0);}
 a.reserve(73);b.reserve(73);assert(a.process(x,ya,73)&&b.process(x,yb,73));assert(std::memcmp(ya,yb,73*f*sizeof(float))==0);
 a.reset();b.reset();assert(a.process(x,ya,73)&&b.process(x,yb,73));assert(std::memcmp(ya,yb,73*f*sizeof(float))==0);
 assert(!b.process(x,x,73));assert(!b.process(x,yb,74));assert(!b.process(nullptr,yb,1));++cases;
 }assert(cases==18);}
''')
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';old=p.read_text();p.write_text(old.replace('#include <dsp_lab/runtime_fir_f32.hpp>','#include <dsp_lab/runtime_polyphase_phase_neon_f32.hpp>').replace('PolyphaseFirF32<Kernel>','PolyphasePhaseNeonF32<Kernel>'))
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),p.read_text().splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
patch=''
for q in [inc/base.name,inc/'runtime_polyphase_phase_neon_f32.hpp',docs,test]:patch+=''.join(difflib.unified_diff([],q.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+q.relative_to(S).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text());commands=[]
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
for kind,flags in [('contracts',[]),('contracts-asan',['-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
 cmd=common+flags+[str(test),'-o',str(OUT/kind)];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(OUT/kind)],check=True)
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=r.workload(name,48000)
 for policy in ('1x','2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,policy)
  y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,policy)
  rows.append({'workload':name,'factor':policy,'block':37,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':study.score(ref,y,48000)})
result={'worker_id':'022','question':'Phase-lane SIMD polyphase Float32 interpolation','kind':'experiment','status':'implemented_and_tested','method':'Private DSP Lab NEON lanes are polyphase outputs; one shared input history, explicit separate multiply/add preserving newest-first phase sums. Decimator remains001scalar. Complete native AppleARM64 SDKwrapper records, no fitting/trimming.','commands':commands,'hashes':{'recipe':sha256(Path(__file__)),'kernel':sha256(inc/'runtime_polyphase_phase_neon_f32.hpp'),'contracts':sha256(test),'candidate':sha256(p),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'contracts':18,'sanitized_contracts':18,'cases':len(rows),'screen_passes':sum(x['metrics']['screen_pass'] for x in rows),'unequal_words':sum(x['metrics']['unequal_float_words'] for x in rows)},'cases':rows,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc.parent)},'conclusion':'Distinct phase-lane interpolation strategy tested against001, retaining full nonlinear wrapper records.','limits':['No timings, CPU benefit, hardware or listening claim.','Auto built but not rendered; integrated049ceilings/state not composed here.','Equality to001 does not qualify independent reference fidelity or upstream alias.','Private API only supports2/4/8, AArch64NEON; full package/otherplatforms/nonfinite handling unqualified.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
