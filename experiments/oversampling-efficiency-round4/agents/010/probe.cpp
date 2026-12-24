#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#define CmsisFirF32 BaselineCmsisFirF32
#include "/private/tmp/fatstack-r4-010/control.hpp"
#undef CmsisFirF32
#include <array>
#include <cstdio>
#include <cstring>
using K=dsp_lab::runtime::CmsisFirF32;
using C=dsp_lab::runtime::BaselineCmsisFirF32;
int main(){
 int checks=0,failures=0,words=0,independent=0;
 auto check=[&](bool ok){++checks;if(!ok)++failures;};
 std::vector<float> taps(33);for(int i=0;i<33;++i)taps[i]=float(((i*17)%31)-15)/99.f;
 std::size_t saved=0;
 for(unsigned stride:{1u,2u}){
  K a,b;C ca,cb;a.configure(taps,64,stride);b.configure(taps,64,stride);ca.configure(taps,64,stride);cb.configure(taps,64,stride);
  check(a.coefficientStorageIdentity()==b.coefficientStorageIdentity());
  saved+=b.coefficientStorageBytes();
  std::array<float,64> l{},r{},ao{},bo{},co{},do_{};
  for(int block=0;block<48;++block){
   for(int i=0;i<64;++i){l[i]=block>37?0.f:float(((i*37+block*13)%97)-48)/29.f;r[i]=block>40?0.f:float(((i*13+block*29)%83)-41)/31.f;}
   if(block==7){a.reset();ca.reset();} // must not reset shared-coeff peer b
   if(block==13){b.reset();cb.reset();}
   if(block==19){auto changed=taps;changed[0]=.03125f;a.configure(changed,64,stride);ca.configure(changed,64,stride);check(a.coefficientStorageIdentity()!=b.coefficientStorageIdentity());}
   if(block==27){a.configure(taps,64,stride);ca.configure(taps,64,stride);check(a.coefficientStorageIdentity()==b.coefficientStorageIdentity());}
   check(a.process(l.data(),ao.data(),64));check(ca.process(l.data(),co.data(),64));
   check(b.process(r.data(),bo.data(),64));check(cb.process(r.data(),do_.data(),64));
   check(std::memcmp(ao.data(),co.data(),64/stride*sizeof(float))==0);
   check(std::memcmp(bo.data(),do_.data(),64/stride*sizeof(float))==0);
   words+=2*64/stride;
   if(std::memcmp(ao.data(),bo.data(),64/stride*sizeof(float)))++independent;
  }
  K differentCapacity;differentCapacity.configure(taps,128,stride);check(differentCapacity.coefficientStorageIdentity()==b.coefficientStorageIdentity());
  check(!differentCapacity.copySignalStateFrom(b));
  K moved(std::move(b));check(moved.coefficientStorageIdentity()==differentCapacity.coefficientStorageIdentity());
  check(moved.process(r.data(),bo.data(),64));check(cb.process(r.data(),do_.data(),64));check(std::memcmp(bo.data(),do_.data(),64/stride*sizeof(float))==0);words+=64/stride;
  moved.reserve(128);check(moved.coefficientStorageIdentity()==differentCapacity.coefficientStorageIdentity());
  check(moved.exclusiveStateBytes()>0);
 }
 K z,p;z.configure({-0.f,.5f},64);p.configure({0.f,.5f},64);check(z.coefficientStorageIdentity()!=p.coefficientStorageIdentity());
 K destroyedPeer;{K shortLived;shortLived.configure(taps,64);destroyedPeer.configure(taps,64);check(shortLived.coefficientStorageIdentity()==destroyedPeer.coefficientStorageIdentity());}
 std::array<float,64> zeros{},out{};check(destroyedPeer.process(zeros.data(),out.data(),64));
 std::printf("{\"checks\":%d,\"failures\":%d,\"compared_words\":%d,\"distinct_stereo_blocks\":%d,\"avoided_duplicate_coefficient_bytes_two_pairs\":%zu}\n",checks,failures,words,independent,saved);
 return failures?1:0;
}
