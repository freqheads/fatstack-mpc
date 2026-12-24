#include <dsp_lab/runtime_prepared_fir_scratch.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include "DynamicsMath.h"
#include "FastApproxMath.h"
#include <array>
#include <iostream>
#include <cstring>
#include <cmath>
using K=dsp_lab::runtime::CmsisFirF32;
int main(){std::uint64_t words=0,fail=0,stale=0,blocks=0,avoided=0,rejections=0;unsigned rng=18018;
for(int factor:{2,4,8}) {
 auto taps=fatstackGuardband::taps(factor);std::vector<float> up,down(taps.begin(),taps.end());for(auto t:taps)up.push_back(float(t*factor));
 dsp_lab::runtime::PolyphaseFirF32<K> a[2],b[2],bad[2]; K da[2],db[2],dn[2];
 for(int c=0;c<2;++c){a[c].configure(up,factor,64);b[c].configure(up,factor,64);bad[c].configure(up,factor,64);da[c].configure(down,64*factor,factor);db[c].configure(down,64*factor,factor);dn[c].configure(down,64*factor,factor);}
 dsp_lab::runtime::PreparedFirScratch<2> scratch;scratch.prepare(64,factor);
 rejections+=!scratch.accepts(65,factor);rejections+=!scratch.accepts(1,factor+1);
 if(!scratch.accepts(0,factor))++fail;
 dsp_lab::runtime::HermiteTanhBlock<512> clip;
 for(int step=0;step<600;++step){int count=step%3==0?1:step%3==1?37:64;
  if(step==211)for(int c=0;c<2;++c){a[c].reset();b[c].reset();bad[c].reset();da[c].reset();db[c].reset();dn[c].reset();}
  if(!scratch.accepts(count,factor))return 2;
  // Poison the whole prepared storage: success may never depend on old zeros.
  for(int c=0;c<2;++c){std::fill_n(scratch.input(c),64,.1875f);std::fill_n(scratch.high(c),64*factor,std::nanf("18"));}
  for(int c=0;c<2;++c){std::array<float,64> in{},outA{},outB{},outN{},badIn{};std::array<float,512> hi{},hiN{};
   for(int n=0;n<count;++n){rng=rng*1664525u+1013904223u;float x=float(int(rng>>8)-8388608)/4194304.f;if(step<4||step>560)x=0;
    if(step%17==0)x=std::ldexp(x,-130);if(step%31==0)x=(n+c)%2?-0.f:0.f;
    in[n]=x;scratch.input(c)[n]=x;badIn[n]=x;}
   badIn[count-1]=.1875f; // Deliberately violate complete-prefix packing.
   if(!a[c].process(in.data(),hi.data(),count)||!b[c].process(scratch.input(c),scratch.high(c),count)||!bad[c].process(badIn.data(),hiN.data(),count))return 3;
   for(int n=0;n<count*factor;++n){++words;if(std::memcmp(&hi[n],scratch.high(c)+n,4))++fail;}
   const float knee=.5f+float(step%11)*.03f;clip.softClip(hi.data(),count*factor,knee);clip.softClip(scratch.high(c),count*factor,knee);clip.softClip(hiN.data(),count*factor,knee);
   da[c].process(hi.data(),outA.data(),count*factor);db[c].process(scratch.high(c),outB.data(),count*factor);dn[c].process(hiN.data(),outN.data(),count*factor);
   for(int n=0;n<count;++n){double gain=.3+double((step+n)%29)*.021;
    float x=float(double(fatstackDynamics::multiply(outA[n],fatstackMath::decibels(-.1f)))*gain);
    float y=float(double(fatstackDynamics::multiply(outB[n],fatstackMath::decibels(-.1f)))*gain);
    ++words;if(std::memcmp(&x,&y,4))++fail;if(std::memcmp(&outA[n],&outN[n],4))++stale;}
  }
  ++blocks;avoided+=2*(64+512); // Source-level baseline value-initialized Float words, not instructions.
 }
}
std::string report="{\"blocks\":"+std::to_string(blocks)+",\"words\":"+std::to_string(words)+",\"mismatches\":"+std::to_string(fail)+",\"stale_pack_negative_differences\":"+std::to_string(stale)+",\"invalid_dimension_rejections\":"+std::to_string(rejections)+",\"source_level_baseline_value_initializations\":"+std::to_string(avoided)+"}";
std::cout<<report<<"\n";std::cerr<<report<<"\n";return fail||!stale||rejections!=6?1:0;
}
