#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <array>
#include <cstdio>
#include <cstring>
#include <memory>
using K=dsp_lab::runtime::CmsisFirF32;
int checks=0, failures=0, words=0;
void check(bool b,const char* label){++checks;if(!b){++failures;std::printf("FAIL %s\n",label);}}
void reject(K& dst,K& bad,K& control,const char* label){
 check(!dst.signalPlanCompatibleWith(bad),label);
 check(!dst.copySignalHistoryFrom(bad),label);
 check(!dst.copySignalStateFrom(bad),label);
 std::array<float,64>x{},a{},b{};for(int i=0;i<64;++i)x[i]=float(i%11-5)*.03125f;
 check(dst.process(x.data(),a.data(),64),"rejection process dst");check(control.process(x.data(),b.data(),64),"rejection process control");
 check(std::memcmp(a.data(),b.data(),64*sizeof(float))==0,"rejection leaves state unchanged");words+=64;
}
int main(){
 const std::vector<float> t{.125f,.25f,.5f,.125f};
 for(unsigned stride:{1u,2u}){
  K a,b,full; a.configure(t,64,stride);b.configure(std::vector<float>(t),64,stride);full.configure(t,64,stride);
  std::array<float,64>x{},z{},oa{},ob{},of{};for(int i=0;i<64;++i){x[i]=float(i%9-4)*.0625f;z[i]=-.13f;}
  check(a.signalPlanCompatibleWith(b),"exact independently configured identity");
  check(a.process(x.data(),oa.data(),64),"source process");check(b.process(z.data(),ob.data(),64),"history dirtied");
  check(full.copySignalStateFrom(a),"full state copy");check(b.copySignalHistoryFrom(a),"live prefix copy");check(b.copySignalHistoryFrom(b),"self history copy");
  for(int n:{2,6,18,38}){check(a.process(x.data(),oa.data(),n),"source continuation");check(b.process(x.data(),ob.data(),n),"prefix continuation");check(full.process(x.data(),of.data(),n),"full continuation");check(!std::memcmp(oa.data(),ob.data(),n/stride*sizeof(float)),"prefix continuation exact");check(!std::memcmp(oa.data(),of.data(),n/stride*sizeof(float)),"full continuation exact");words+=2*n/stride;}
 }
 K dst,control,bad;dst.configure(t,64);control.configure(t,64);
 bad.configure({.25f,.125f,.5f,.125f},64);reject(dst,bad,control,"equal sum permutation rejected");
 bad.configure(t,128);reject(dst,bad,control,"different maximum/state extent rejected");
 bad.configure(t,64,2);reject(dst,bad,control,"different stride rejected");
 K za,zb;za.configure({0.f,.5f},64);zb.configure({-0.f,.5f},64);check(!za.signalPlanCompatibleWith(zb),"signed zero identity differs");check(!za.copySignalHistoryFrom(zb),"signed zero copy rejects");
 K e;check(!e.signalPlanCompatibleWith(e),"empty fails closed");check(!e.copySignalHistoryFrom(e),"empty history fails closed");check(!e.copySignalStateFrom(e),"empty state fails closed");
 K live;{K peer;peer.configure(t,64);live.configure(t,64);check(live.signalPlanCompatibleWith(peer),"live peer identity");}
 K fresh;fresh.configure(t,64);check(live.signalPlanCompatibleWith(fresh),"identity survives peer destruction");
 for(int i=0;i<100;++i){K dead;dead.configure({float(i),.25f,.5f,.125f},64);check(!live.signalPlanCompatibleWith(dead),"expired registry/churn does not collide");}
 check(live.copySignalHistoryFrom(fresh),"live after churn");
 fresh.reserve(128);check(!live.signalPlanCompatibleWith(fresh),"reserve changes identity");
 try {fresh.configure({},64);}catch(...){ }check(!fresh.signalPlanCompatibleWith(live),"failed configure clears identity");
 std::printf("{\"checks\":%d,\"failures\":%d,\"exact_compared_words\":%d}\n",checks,failures,words);return failures?1:0;
}
