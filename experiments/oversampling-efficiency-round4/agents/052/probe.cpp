#include <dsp_lab/runtime_smoothing_dispatch.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <cmath>
#include "production_smooth.inc"
namespace rt=dsp_lab::runtime;
using Cache=rt::SettledSmoothingDispatch<float,rt::SmoothingForm::fusedDecay,rt::Settle::stagnation>;
uint32_t bits(float x){uint32_t u;std::memcpy(&u,&x,4);return u;}
uint64_t compared=0,hits=0,failures=0,hash=1469598103934665603ull;
void check(float a,float b){++compared; if(bits(a)!=bits(b))++failures;hash^=bits(b);hash*=1099511628211ull;}
// The six smoothFloat controls retain their own caller-owned sleep counters.
void cohort(int block,float decay,int frames){
 std::array<float,6>a{0,1,-8,.3f,.9f,1200},b=a;
 std::array<Cache,6> cache;
 std::array<uint64_t,6> sleep{};
 for(int off=0;off<frames;off+=block){
  const int count=std::min(block,frames-off);
  const int phase=(off/4096)%4;
  std::array<float,6> target=phase==0?std::array<float,6>{0,1,-8,.3f,.9f,1200}:phase==1?std::array<float,6>{12,-4,0,1,.99f,8000}:phase==2?std::array<float,6>{0,0,0,0,0,0}:std::array<float,6>{-3,7,5,.2f,1,20};
  if(off>=frames/2 && off-block<frames/2){a={};b={};for(auto&c:cache)c.invalidate();sleep={};}
  for(int chunk=0;chunk<count;chunk+=64){int nframes=std::min(64,count-chunk);
   for(int k=0;k<6;++k){
    // Exact source absorption expression; dirty membership remains caller-owned.
    const bool pa=a[k]!=target[k],pb=b[k]!=target[k];if(pa!=pb)++failures;
    if(decay>0.f && std::fma(decay,a[k]-target[k],target[k])==a[k])a[k]=target[k];
    if(decay>0.f && std::fma(decay,b[k]-target[k],target[k])==b[k])b[k]=target[k];
    bool awake=((off+chunk)/1024+k)%5!=0;
    float wake=awake?rt::elapsedDecay(decay,sleep[k]+1):decay;
    if(awake)sleep[k]=0;else sleep[k]+=nframes;
    for(int n=0;n<nframes;++n){if(awake){float c=n==0?wake:decay;bool hit=false;a[k]=smoothFloat(a[k],target[k],c);b[k]=cache[k].step(b[k],target[k],c,0,&hit);hits+=hit;}check(a[k],b[k]);}
   }
  }
 }
}
int main(){
 for(float rate:{8000.f,44100.f,48000.f,96000.f,192000.f}){
  const float decay=std::exp(-1.f/(.01f*rate));
  for(int block:{1,37,128,511})cohort(block,decay,32768);
 }
 const float tiny=std::numeric_limits<float>::denorm_min();
 std::array<float,12> states={0.f,-0.f,tiny,-tiny,1.f,-1.f,1e-30f,-1e-30f,1e30f,-1e30f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()};
 for(float s:states)for(float t:states)for(float c:{0.f,tiny,.5f,.999f,1.f}){
  Cache d;float a=s,b=s;
  for(int n=0;n<128;++n){bool hit=false;float coefficient=n==64?.25f:c;
   a=smoothFloat(a,t,coefficient);b=d.step(b,t,coefficient,0,&hit);hits+=hit;check(a,b);
  }
 }
 // An apparent fixed point under c=1 must not survive a later elapsed/wake c=.5.
 rt::SettledSmoothingDispatch<float,rt::SmoothingForm::fusedDecay,rt::Settle::none> none;
 bool hit=false;none.step(0.f,1.f,1.f);float changed=none.step(0.f,1.f,.5f,0,&hit);
 const bool changed_ok=bits(changed)==bits(.5f)&&!hit;if(!changed_ok)++failures;
 // Value-equality shortcut is observably wrong for signed zero.
 float signed_expected=smoothFloat(-0.f,+0.f,.5f);
 bool unsafe_signed_zero_detected=bits(-0.f)!=bits(signed_expected);
 if(!unsafe_signed_zero_detected)++failures;
 // Every prefix is compared online; no suffix is allowed to revise past output.
 std::cout<<"{\"compared\":"<<compared<<",\"dispatch_hits\":"<<hits<<",\"bit_failures\":"<<failures<<",\"stream_fnv1a64\":"<<hash<<",\"coefficient_change_invalidated\":"<<(changed_ok?"true":"false")<<",\"unsafe_equal_shortcut_rejected\":"<<(unsafe_signed_zero_detected?"true":"false")<<"}\n";
 return failures?1:0;
}
