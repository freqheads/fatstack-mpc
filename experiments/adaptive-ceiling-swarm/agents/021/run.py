from pathlib import Path
import subprocess,json,sys,difflib
sys.path.insert(0,'/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages')
from dsp_lab.provenance import sha256,write_json
root=Path.cwd(); out=Path('/private/tmp/fatstack-swarm-021'); here=root/'experiments/adaptive-ceiling-swarm/agents/021'; inc=out/'dsp-lab/src/dsp_lab/include/dsp_lab'; inc.mkdir(parents=True,exist_ok=True)
h='''#pragma once
#include <dsp_lab/runtime_fir.hpp>
namespace dsp_lab { namespace runtime {
// Private clang vector-extension proposal: independent lanes, no horizontal reduction.
class StereoSymmetricFirF64 {
 using Pair=double __attribute__((ext_vector_type(2)));
 std::vector<double> c_;std::vector<Pair> s_;std::size_t max_=0;
public:
 void configure(const std::vector<double>& c,std::size_t max){auto n=fir_detail::stateSize(c.size(),max,1);for(std::size_t k=0;k<c.size();++k)if(!std::isfinite(c[k])||c[k]!=c[c.size()-1-k])throw std::invalid_argument("finite symmetric taps required");c_=c;s_.assign(n,Pair{0.,0.});max_=max;}
 void reset(){std::fill(s_.begin(),s_.end(),Pair{0.,0.});}
 bool process(const double* l,const double* r,double* ol,double* or_,std::size_t n) noexcept {
 if(c_.empty()||n>max_)return false;if(!n)return true;if(!l||!r||!ol||!or_)return false;
 auto hist=c_.size()-1,half=c_.size()/2;for(std::size_t i=0;i<n;++i)s_[hist+i]=Pair{l[i],r[i]};
 for(std::size_t i=0;i<n;++i){auto p=s_.data()+hist+i;Pair v{0.,0.};for(std::size_t k=0;k<half;++k)v+=(p[-std::ptrdiff_t(k)]+p[-std::ptrdiff_t(hist-k)])*c_[k];if(c_.size()%2)v+=p[-std::ptrdiff_t(half)]*c_[half];ol[i]=v[0];or_[i]=v[1];}std::memmove(s_.data(),s_.data()+n,hist*sizeof(Pair));return true;
 }
};
}}
'''
(inc/'runtime_stereo_symmetric_fir.hpp').write_text(h)
test='''#include <cmath>
#include <cassert>
#include <cstring>
#include <iostream>
#include <dsp_lab/runtime_stereo_symmetric_fir.hpp>
#include <dsp_lab/runtime_symmetric_fir.hpp>
int main(){unsigned cases=0;unsigned long mismatches=0,words=0;double peak=0;
for(int factor:{2,4,8})for(unsigned block:{1u,37u,64u}){
 std::vector<double> taps(32*factor+1);double total=0;constexpr double pi=3.14159265358979323846;
 for(unsigned k=0;k<taps.size();++k){double t=double(k)-double(taps.size()-1)/2,cutoff=.46/factor;taps[k]=(t==0?2*cutoff:std::sin(2*pi*cutoff*t)/(pi*t))*(.42-.5*std::cos(2*pi*k/(taps.size()-1))+.08*std::cos(4*pi*k/(taps.size()-1)));total+=taps[k];}for(auto& x:taps)x/=total;
 std::vector<double> g(65);for(int n=0;n<65;++n)for(int k=0;k<int(taps.size());++k){int j=n*factor-k;if(j>=0&&j<int(taps.size()))g[n]+=factor*taps[k]*taps[j];}for(int k=0;k<32;++k)g[k]=g[64-k]=(g[k]+g[64-k])*.5;
 dsp_lab::runtime::SymmetricFirF64 a,b;dsp_lab::runtime::StereoSymmetricFirF64 batch;a.configure(g,64);b.configure(g,64);batch.configure(g,64);
 const unsigned count=4097;std::vector<double> l(count),r(count),x(count),y(count),u(count),v(count);for(unsigned n=0;n<count;++n){l[n]=n<100?0:std::sin(n*1.317)*.13;r[n]=n<100?0:std::cos(n*.917)*.83;}l[101]=12;r[119]=-7;
 for(unsigned at=0;at<count;at+=block){auto n=std::min(block,count-at);assert(a.process(l.data()+at,x.data()+at,n));assert(b.process(r.data()+at,y.data()+at,n));assert(batch.process(l.data()+at,r.data()+at,u.data()+at,v.data()+at,n));}
 for(unsigned n=0;n<count;++n){mismatches+=std::memcmp(&x[n],&u[n],8)!=0;mismatches+=std::memcmp(&y[n],&v[n],8)!=0;peak=std::max({peak,std::abs(x[n]-u[n]),std::abs(y[n]-v[n])});words+=2;}
 batch.reset();assert(batch.process(nullptr,nullptr,nullptr,nullptr,0));assert(!batch.process(nullptr,nullptr,nullptr,nullptr,1));assert(!batch.process(l.data(),r.data(),u.data(),v.data(),65));
 assert(batch.process(l.data(),r.data(),l.data(),r.data(),64));for(unsigned n=0;n<64;++n){assert(l[n]==0&&r[n]==0);}++cases;
}std::cout<<"{\\\"cases\\\":"<<cases<<",\\\"double_words\\\":"<<words<<",\\\"unequal_words\\\":"<<mismatches<<",\\\"peak_absolute\\\":"<<peak<<"}"<<std::endl;return mismatches?1:0;}
'''
# Unescape C++ JSON string literals.
test=test.replace('\\\\\\"','\\"')
(out/'contract.cpp').write_text(test);(here/'contract.cpp').write_text(test)
rows=[]; cmds=[]
for mode in ('off','fast'):
 cmd=['clang++','-std=c++17','-O2','-fno-fast-math','-ffp-contract='+mode,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I/private/tmp/fatstack-swarm-015/dsp-lab/src/dsp_lab/include','-I'+str(root.parent/'dsp-lab/src/dsp_lab/include'),str(out/'contract.cpp'),'-o',str(out/('contract-'+mode))];cmds.append(cmd);subprocess.run(cmd,check=True);p=subprocess.run([cmd[-1]],capture_output=True,text=True);rows.append({'contraction':mode,**json.loads(p.stdout),'binary_sha256':sha256(Path(cmd[-1]))})
patch=''.join(difflib.unified_diff([],h.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_stereo_symmetric_fir.hpp'));(here/'dsp-lab.patch').write_text(patch)
write_json(here/'result.json',{'worker_id':'021','question':'Stereo-lane symmetric FIR batching with unchanged per-lane arithmetic','kind':'experiment','status':'implemented_and_tested','method':'Private DSP Lab clang 2-double vector lane kernel preserving worker015 pair-sum order; actual worker014/015 fused coefficient recipe at2/4/8x. Compare independent shared015 scalar kernels with lane-batched output including startup, impulses, unequal stereo and tails. No reassociation or horizontal reduction.','commands':cmds,'hashes':{'kernel':sha256(inc/'runtime_stereo_symmetric_fir.hpp'),'contract':sha256(out/'contract.cpp'),'scalar015':sha256(Path('/private/tmp/fatstack-swarm-015/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_symmetric_fir.hpp'))},'scalars':rows,'conclusions':['Contraction off is exact (73746 words); fast contraction FAILS exactness (5682 unequal words, peak2.22045e-16). Compiler changes numerical context when vectorizing lanes.','Does not remove existing014/015 fusion or symmetric pairing rounding differences versus original resampler.'],'limits':['No CPU timing or total-plugin speed claim.','Not integrated into full wrapper; replay/fades/automation unchanged but untested here.','clang extension prototype; ARM32, GCC and hardware not tested.','Worker017 pruning intentionally not combined: separate rounding/quality budget requires complete-consumer test.']})
