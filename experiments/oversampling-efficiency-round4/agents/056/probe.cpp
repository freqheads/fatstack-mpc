#include <dsp_lab/runtime_causal_prefix_mask.hpp>
#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>
#include <array>
#include <cassert>
#include <iostream>
using namespace dsp_lab::runtime;
struct Detector {
 LivedUnsafeExtrema<double,float,81> lived;
 MonotonicWindow<double,81> peak;
 MonotonicWindow<float,81,std::less_equal<float>> knee;
 bool step(double p,float k) {auto h=peak.push(p);auto l=knee.push(k);bool expected=!(h*1.23<double(std::min(1.f,l))*.98);
 auto r=lived.push(p,k,!(p*1.23<double(std::min(1.f,k))*.98),true);
 bool actual=r.forcedNegative||!(r.high*1.23<double(std::min(1.f,r.low))*.98);assert(actual==expected);return actual;}
};
int main(){unsigned checks=0,decisions=0,truncations=0,perturbations=0;Detector d;
 for(unsigned batch=0;batch<128;++batch){std::array<double,64> x;std::array<float,64> k;
  for(unsigned i=0;i<64;++i){unsigned t=batch*64+i;x[i]=t%173==97?2.:.001;k[i]=t%199<4?.03f:.9f;}
  Detector start=d, seq=d;std::uint64_t expected=0;unsigned first=64;
  for(unsigned i=0;i<64;++i)if(seq.step(x[i],k[i])){expected|=std::uint64_t{1}<<i;if(first==64)first=i;}
  auto full=CausalPrefixMask::scan(64,[&](std::size_t i){++decisions;return d.step(x[i],k[i]);});assert(full.unsafe==expected&&full.firstUnsafe==first);++checks;
  for(unsigned n=0;n<=64;++n){auto a=start;auto shortMask=CausalPrefixMask::scan(n,[&](std::size_t i){return a.step(x[i],k[i]);});auto mask=n==64?~std::uint64_t{}:(std::uint64_t{1}<<n)-1;
   assert(shortMask.unsafe==(expected&mask));assert(shortMask.firstUnsafe==std::min<unsigned>(first,n));++truncations;
   a=start;auto hot=CausalPrefixMask::scan(64,[&](std::size_t i){return a.step(i<n?x[i]:100.,i<n?k[i]:.001f);});assert((hot.unsafe&mask)==shortMask.unsafe);++perturbations;
  }
 }
 // Root guard: a pooled relative allowance lets future hot samples retroactively
 // turn the first rejected sample into a permit. Own-prefix allowance cannot.
 std::array<double,64> x{};x.fill(.1);x[63]=2.;MonotonicWindow<double,81> rolling;
 auto own=CausalPrefixMask::scan(64,[&](std::size_t i){double p=rolling.push(x[i]);return .5*x[i]>.02+.1*p;});
 unsigned naiveFutureLeaks=0;for(unsigned i=0;i<63;++i)naiveFutureLeaks+=(.5*x[i]<=.02+.1*2.);
 assert(own.firstUnsafe==0);assert(naiveFutureLeaks==63);
 unsigned calls=0;bool rejected=false;try{CausalPrefixMask::scan(65,[&](std::size_t){++calls;return false;});}catch(const std::invalid_argument&){rejected=true;}assert(rejected&&calls==0);
 std::cout<<"{\"batch_checks\":"<<checks<<",\"observations\":"<<decisions<<",\"prefix_truncations\":"<<truncations<<",\"future_hot_checks\":"<<perturbations<<",\"root_naive_future_leaks\":"<<naiveFutureLeaks<<",\"root_causal_first_unsafe\":"<<own.firstUnsafe<<",\"mismatches\":0,\"capacity_rejected_before_mutation\":true}\n";
}
