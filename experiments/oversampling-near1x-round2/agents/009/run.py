from pathlib import Path
import shutil,subprocess,json,difflib,importlib.util,sys,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-009');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',inc)
header=r'''#pragma once
#include <dsp_lab/runtime_fir_f32.hpp>
#include <array>
namespace dsp_lab { namespace runtime {
// Two disjoint planar channels; shared coefficients/traversal, scalar separate accumulators.
class FirPairF32 {
 std::vector<float> coeffs_;std::array<std::vector<float>,2> state_;std::size_t maximum_=0;unsigned stride_=1;
public:
 void configure(const std::vector<float>& c,std::size_t m,unsigned s=1){auto n=fir32_detail::stateSize(c.size(),m,s);coeffs_=c;for(auto& v:state_)v.assign(n,0);maximum_=m;stride_=s;}
 void reset() noexcept {for(auto& v:state_)std::fill(v.begin(),v.end(),0);}
 std::size_t storageBytes()const noexcept{return (coeffs_.capacity()+state_[0].capacity()+state_[1].capacity())*sizeof(float);}
 bool process(const float* l,const float* r,float* ol,float* or_,std::size_t n) noexcept {
  if(coeffs_.empty()||n>maximum_||n%stride_)return false;if(!n)return true;if(!l||!r||!ol||!or_)return false;
  auto h=coeffs_.size()-1;std::copy_n(l,n,state_[0].data()+h);std::copy_n(r,n,state_[1].data()+h);
  for(std::size_t i=0;i<n/stride_;++i){auto* a=state_[0].data()+h+i*stride_;auto* b=state_[1].data()+h+i*stride_;float x=0,y=0;
   for(std::size_t k=0;k<coeffs_.size();++k){auto j=static_cast<std::ptrdiff_t>(k);const float c=coeffs_[k];x+=a[-j]*c;y+=b[-j]*c;}ol[i]=x;or_[i]=y;}
  for(auto& v:state_)std::memmove(v.data(),v.data()+n,h*sizeof(float));return true;
 }
};
class PolyphasePairF32 {
 std::vector<FirPairF32> phases_;std::array<std::vector<float>,2> scratch_;std::size_t maximum_=0;
public:
 void configure(const std::vector<float>& c,unsigned f,std::size_t m){if(f==0||f>255||c.size()<f||!m||m>UINT32_MAX/f)throw std::invalid_argument("Invalid pair phase config");fir32_detail::stateSize(c.size(),m*f,f);phases_.resize(f);for(unsigned p=0;p<f;++p){std::vector<float> t;for(std::size_t k=p;k<c.size();k+=f)t.push_back(c[k]);phases_[p].configure(t,m);}for(auto& v:scratch_)v.assign(m,0);maximum_=m;}
 void reset()noexcept{for(auto& p:phases_)p.reset();for(auto& v:scratch_)std::fill(v.begin(),v.end(),0);}
 std::size_t storageBytes()const noexcept{std::size_t n=(scratch_[0].capacity()+scratch_[1].capacity())*sizeof(float);for(auto& p:phases_)n+=p.storageBytes();return n;}
 bool process(const float* l,const float* r,float* ol,float* or_,std::size_t n)noexcept{if(phases_.empty()||n>maximum_)return false;if(!n)return true;if(!l||!r||!ol||!or_)return false;for(std::size_t p=0;p<phases_.size();++p){if(!phases_[p].process(l,r,scratch_[0].data(),scratch_[1].data(),n))return false;for(std::size_t i=0;i<n;++i){ol[i*phases_.size()+p]=scratch_[0][i];or_[i*phases_.size()+p]=scratch_[1][i];}}return true;}
};
}}
'''
(inc/'runtime_fir_pair_f32.hpp').write_text(header)
doc=shared/'docs/api/runtime_fir_pair_f32.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# Paired planar Float32 FIR prototype
FirPairF32.configure(coefficients newest-first, maximum consumed samples, stride=1) consumes full planar input and emits phase0 stride samples. PolyphasePairF32.configure(coefficients, factor, maximum base frames) emits time-interleaved phases per planar output. Float coefficients/history/products/ordered sums; caller strict FP policy, no SIMD intrinsics. process(left,right,outLeft,outRight,count) requires all four ranges disjoint for polyphase; FIR snapshots both inputs before writes, output ranges must be distinct. Config/reset outside process; processing allocation-free. No reserve in this bounded proposal; oversized/invalid dimensions/null reject false. Zero length accepts configured kernels. Setup exceptions follow scalar FIR validation. Reset clears histories. Delay follows coefficients; no added delay. Ownership internal vectors, no borrowed memory. API deliberately explicit two-channel mechanism, not mono detection. Example identity taps {1.f}: process(a,b,x,y,n) returns x=a,y=b. Packaging/full-suite/production API acceptance pending.
''')
test=shared/'tests/cpp/pair.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text(r'''#include <dsp_lab/runtime_fir_pair_f32.hpp>
#include <cassert>
#include <cstring>
int main(){using namespace dsp_lab::runtime;for(unsigned f:{1,2,4,8})for(int t:{9,33,65}){std::vector<float> c(t);for(int i=0;i<t;++i)c[i]=float(i%7-3)*.013f;PolyphasePairF32 p;PolyphaseFirF32<FirF32> l,r;p.configure(c,f,64);l.configure(c,f,64);r.configure(c,f,64);float a[64],b[64],x[512],y[512],u[512],v[512];for(int i=0;i<64;++i){a[i]=float(i%13-6)*.1f;b[i]=float(i%11-5)*-.11f;}for(int n:{1,37,64,13}){assert(p.process(a,b,x,y,n));assert(l.process(a,u,n));assert(r.process(b,v,n));assert(!std::memcmp(x,u,n*f*4));assert(!std::memcmp(y,v,n*f*4));}p.reset();l.reset();r.reset();assert(p.process(a,b,x,y,37));l.process(a,u,37);r.process(b,v,37);assert(!std::memcmp(x,u,37*f*4));assert(!std::memcmp(y,v,37*f*4));assert(!p.process(a,b,x,y,65));}for(unsigned stride:{1,2,4,8})for(int t:{9,33,65}){std::vector<float> c(t,.013f);FirPairF32 p;FirF32 l,r;p.configure(c,64,stride);l.configure(c,64,stride);r.configure(c,64,stride);float a[64],b[64],x[64],y[64],u[64],v[64];for(int i=0;i<64;++i){a[i]=float(i%13-6)*.1f;b[i]=float(i%11-5)*-.11f;}for(int q=0;q<3;++q){assert(p.process(a,b,x,y,64));l.process(a,u,64);r.process(b,v,64);assert(!std::memcmp(x,u,(64/stride)*4));assert(!std::memcmp(y,v,(64/stride)*4));}p.reset();l.reset();r.reset();assert(p.process(a,b,x,y,64));l.process(a,u,64);r.process(b,v,64);assert(!std::memcmp(x,u,(64/stride)*4));assert(!std::memcmp(y,v,(64/stride)*4));}return 0;}''')
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';original=p.read_text();s=original.replace('#include <dsp_lab/runtime_fir_f32.hpp>','#include <dsp_lab/runtime_fir_pair_f32.hpp>')
s=s.replace('std::array<dsp_lab::runtime::PolyphaseFirF32<Kernel>,2> up;','dsp_lab::runtime::PolyphasePairF32 up;').replace('std::array<Kernel,2> down;','dsp_lab::runtime::FirPairF32 down;')
s=s.replace('for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);down[c].configure(down32,std::size_t(64*f),unsigned(f));}','up.configure(up32,unsigned(f),64);down.configure(down32,std::size_t(64*f),unsigned(f));').replace('void reset(){for(int c=0;c<2;++c){up[c].reset();down[c].reset();}}','void reset(){up.reset();down.reset();}')
s=s.replace('for(int c=0;c<2;++c){\n                std::array<float,64> in{};std::array<float,512> hi{};\n                for(int n=0;n<count;++n)in[n]=history[(start+n)&127].input[c];\n                up[c].process(in.data(),hi.data(),std::size_t(count));','std::array<std::array<float,64>,2> in{};std::array<std::array<float,512>,2> hi{};\n            for(int c=0;c<2;++c)for(int n=0;n<count;++n)in[c][n]=history[(start+n)&127].input[c];\n            up.process(in[0].data(),in[1].data(),hi[0].data(),hi[1].data(),std::size_t(count));\n            for(int c=0;c<2;++c){')
s=s.replace('float(hi[n*factor+phase])','float(hi[c][n*factor+phase])').replace('hi[n*factor+phase]=','hi[c][n*factor+phase]=')
s=s.replace('                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));\n            }','            }\n            down.process(hi[0].data(),hi[1].data(),output[0].data(),output[1].data(),std::size_t(count*factor));')
s=s.replace('for(const auto& p:paths)for(int c=0;c<2;++c)bytes+=p.up[c].storageBytes()+p.down[c].storageBytes();','for(const auto& p:paths)bytes+=p.up.storageBytes()+p.down.storageBytes();')
p.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
patch=''
for pth in (inc/'runtime_fir_pair_f32.hpp',doc,test):patch+=''.join(difflib.unified_diff([],pth.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+pth.relative_to(shared).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text());common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework'];commands=[]
for flags,name in [([], 'contracts'),(['-fsanitize=address,undefined'],'contracts-sanitized')]:
 cmd=common+flags+[str(test),'-o',str(OUT/name)];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(OUT/name)],check=True,capture_output=True)
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(name,48000)
 for policy in ('1x','2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,policy)
  y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,policy)
  rows.append({'workload':name,'factor':policy,'metrics':study.score(ref,y,48000),'trace':trace,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest()})
r={'worker_id':'009','question':'Paired planar stereo Float32 FIR/phase traversal through nonlinear wrapper','kind':'experiment','status':'implemented_and_tested','method':'Shared pair-channel loop with one coefficient traversal and scalar independent left/right accumulators, no SIMD intrinsics; distinct004 output-laneNEON/043stereolaneSIMD. FullnativeAppleARM64SDKwrapper strictcontractionoff.','commands':commands,'scalar_results':{'generic_phase_contracts':12,'generic_decimation_contracts':12,'sanitizers':'ASAN+UBSAN pass','cases':len(rows),'screen_passes':sum(z['metrics']['screen_pass'] for z in rows),'unequal_float_words':sum(z['metrics']['unequal_float_words'] for z in rows)},'cases':rows,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc.parent)},'hashes':{str(q):sha256(q) for q in [p,inc/'runtime_fir_pair_f32.hpp',OUT/'manual.dylib',OUT/'auto.dylib',Path(__file__)]},'conclusion':'Actualpairedtraversal wrapper tested; no timing orCPUclaim.','limits':['No CPUtimings/hardware/listening/independentreferencefidelity.','Auto compiled but notrendered; no integratedstate/ceilings claim.','Generic API explicit disjoint callerprecondition; no reserveentrypoint; fullsuite/package/publishedpin pending.','Wholewrapper equality to001 inherits sharedfilter/upstreamalias and finiteinput limits.']};write_json(HERE/'result.json',r);print(json.dumps(r['scalar_results']))
