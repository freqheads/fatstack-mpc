#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <array>
#include <cstdio>
#include <cstring>
using K=dsp_lab::runtime::CmsisFirF32;
int main(){
 int checks=0,failures=0,words=0;
 auto check=[&](bool x){++checks;if(!x)++failures;};
 std::vector<float> taps={.1f,.2f,.3f,.4f};
 for(unsigned stride:{1u,2u}){
  K a,b;a.configure(taps,64,stride);b.configure(taps,64,stride);
  std::array<float,64> in{},oa{},ob{};
  for(int phase=0;phase<9;++phase){
   for(int i=0;i<64;++i)in[i]=float(((i*37+phase*13)%97)-48)/29.f;
   check(a.process(in.data(),oa.data(),64));
  }
  check(b.copySignalStateFrom(a));
  for(int phase=0;phase<3;++phase){
   for(int i=0;i<64;++i)in[i]=phase==2?0.f:float(((i*17+phase)%53)-26)/31.f;
   check(a.process(in.data(),oa.data(),64));check(b.process(in.data(),ob.data(),64));
   check(std::memcmp(oa.data(),ob.data(),(64/stride)*sizeof(float))==0);words+=64/stride;
  }
  b.reset();check(b.copySignalStateFrom(a));
  check(a.process(in.data(),oa.data(),64));check(b.process(in.data(),ob.data(),64));
  check(std::memcmp(oa.data(),ob.data(),(64/stride)*sizeof(float))==0);words+=64/stride;
  K wrong;wrong.configure({.2f,.1f,.4f,.3f},64,stride);check(!wrong.copySignalStateFrom(a));
  wrong.configure(taps,128,stride);check(!wrong.copySignalStateFrom(a));
  wrong.configure(taps,64,stride==1?2:1);check(!wrong.copySignalStateFrom(a));
  b.reserve(128);check(!b.copySignalStateFrom(a));
  a.reserve(128);check(b.copySignalStateFrom(a));
  check(a.process(in.data(),oa.data(),64));check(b.process(in.data(),ob.data(),64));
  check(std::memcmp(oa.data(),ob.data(),(64/stride)*sizeof(float))==0);words+=64/stride;
 }
 K zeroA,zeroB;zeroA.configure({0.f,.5f},64);zeroB.configure({-0.f,.5f},64);check(!zeroA.copySignalStateFrom(zeroB));
 K emptyA,emptyB;check(!emptyA.copySignalStateFrom(emptyB));
 std::printf("{\"checks\":%d,\"failures\":%d,\"compared_words\":%d}\n",checks,failures,words);
 return failures?1:0;
}
