#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#define CmsisFirF32 ControlFir
#include "/private/tmp/fatstack-r4-019/control.hpp"
#undef CmsisFirF32
#define CmsisFirF32 NegativeFir
#include "/private/tmp/fatstack-r4-019/negative.hpp"
#undef CmsisFirF32
#include <array>
#include <cstdio>
using K=dsp_lab::runtime::CmsisFirF32;
using C=dsp_lab::runtime::ControlFir;
using N=dsp_lab::runtime::NegativeFir;
int main(){
 unsigned long long checks=0,failures=0,words=0,negative=0,copied=0,scanned=0,full=0,resets=0;
 auto check=[&](bool v){++checks;if(!v)++failures;};
 for(int nt:{9,33,129})for(unsigned stride:{1u,2u,4u,8u}){
  std::vector<float> taps(nt);for(int i=0;i<nt;++i)taps[i]=float(((i*17)%31)-15)/99.f;
  K a,b;C ca,cb;N na,nb;
  a.configure(taps,512,stride);b.configure(taps,512,stride);ca.configure(taps,512,stride);cb.configure(taps,512,stride);na.configure(taps,512,stride);nb.configure(taps,512,stride);
  std::array<float,512> x{},y{},z{},ao{},bo{},co{},doo{},no{},nao{};
  for(int step=0;step<100;++step){
   int count=std::array<int,6>{1,3,7,16,37,64}[step%6]*stride;
   for(int i=0;i<count;++i){x[i]=step>80?0.f:float(((i*31+step*19)%113)-56)/73.f;y[i]=step>85?-0.f:float(((i*17+step*37)%107)-53)/79.f;z[i]=float(((i*43+step*23)%97)-48)/83.f;}
   if(step%17==0){a.reset();b.reset();ca.reset();cb.reset();na.reset();nb.reset();++resets;}
   check(a.process(x.data(),ao.data(),count));check(ca.process(x.data(),co.data(),count));check(na.process(x.data(),nao.data(),count));
   check(b.process(y.data(),bo.data(),count));check(cb.process(y.data(),doo.data(),count));check(nb.process(y.data(),no.data(),count));
   check(b.copySignalHistoryDirtyFrom(a));check(cb.copySignalStateFrom(ca));check(nb.copySignalHistoryDirtyFrom(na));
   full+=std::size_t(nt+512-1+8);
   check(b.process(z.data(),bo.data(),count));check(cb.process(z.data(),doo.data(),count));check(nb.process(z.data(),no.data(),count));
   for(int i=0;i<count/int(stride);++i){++words;check(std::memcmp(&bo[i],&doo[i],sizeof(float))==0);if(std::memcmp(&no[i],&doo[i],sizeof(float)))++negative;}
  }
  copied+=b.dirtyCopiedWords;scanned+=b.dirtyScannedWords;
  K incompatible;incompatible.configure(taps,256,stride);check(!b.copySignalHistoryDirtyFrom(incompatible));
  auto perm=taps;perm[0]=-perm[0];incompatible.configure(perm,512,stride);check(!b.copySignalHistoryDirtyFrom(incompatible));
 }
 check(negative>0);
 std::printf("{\"checks\":%llu,\"failures\":%llu,\"words\":%llu,\"negative_different_words\":%llu,\"dirty_copied_words\":%llu,\"dirty_comparison_attempts\":%llu,\"baseline_full_copied_words\":%llu,\"resets\":%llu}\n",checks,failures,words,negative,copied,scanned,full,resets);
 std::fprintf(stderr,"{\"checks\":%llu,\"failures\":%llu,\"words\":%llu,\"negative_different_words\":%llu,\"dirty_copied_words\":%llu,\"dirty_comparison_attempts\":%llu,\"baseline_full_copied_words\":%llu,\"resets\":%llu}\n",checks,failures,words,negative,copied,scanned,full,resets);
 return failures?1:0;
}
