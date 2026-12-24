#include <dsp_lab/runtime_polyphase_scatter_f32.hpp>
#include "GuardbandCoefficients.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
#include <cstdint>
using namespace dsp_lab::runtime;
struct Trace : CmsisFirF32 {
 static inline std::vector<std::vector<float>> snapshots;
 bool process(const float* x,float* y,std::size_t n) noexcept {bool ok=CmsisFirF32::process(x,y,n);snapshots.push_back(stateWords());return ok;}
 bool processScattered(const float* x,float* y,std::size_t n,unsigned s) noexcept {bool ok=CmsisFirF32::processScattered(x,y,n,s);snapshots.push_back(stateWords());return ok;}
};
static bool eq(const std::vector<float>& a,const std::vector<float>& b) {return a.size()==b.size()&&!std::memcmp(a.data(),b.data(),a.size()*4);}
static float clip(float v,float knee) { if(v>knee)return knee+std::tanh(v-knee);if(v< -knee)return -knee+std::tanh(v+knee);return v; }
int main(){
 std::uint64_t compared=0,states=0,scratchStores=0,scratchReads=0,outputs=0,hash=1469598103934665603ull;int failures=0,poisonFailures=0,negative=0,cases=0;
 for(int factor:{2,4,8})for(int channel:{0,1})for(int partition:{0,1}) {
  auto taps=fatstackGuardband::taps(factor);std::vector<float> downTaps(taps.begin(),taps.end()),upTaps=downTaps;for(auto& x:upTaps)x*=factor;
  PolyphaseFirF32<Trace> baseline;PolyphaseScatterFirF32<Trace> candidate;CmsisFirF32 db,dc;
  baseline.configure(upTaps,factor,64);candidate.configure(upTaps,factor,64);db.configure(downTaps,64*factor,factor);dc.configure(downTaps,64*factor,factor);
  std::uint32_t rng=1234+channel;std::size_t pos=0; ++cases;
  const int sizes[]{1,7,8,13,37,64,3,31};
  for(int block=0;block<160;++block){
   const int n=partition? sizes[block%8]:64;
   if(block==79){baseline.reset();candidate.reset();db.reset();dc.reset();}
   std::array<float,64> input{};std::array<float,514> hb,hc;hb.fill(NAN);hc.fill(NAN);hb[0]=hc[0]=12345;hb[n*factor+1]=hc[n*factor+1]=-12345;
   for(int j=0;j<n;++j){rng=rng*1664525u+1013904223u;float noise=(float(int(rng>>9)-4194304)/4194304.f);input[j]=(block<3||block>120)?0.f:((block==3&&j==0)?2.f:noise*(channel?2.7f:.7f));}
   Trace::snapshots.clear();if(!baseline.process(input.data(),hb.data()+1,n))++failures;auto sb=Trace::snapshots;
   Trace::snapshots.clear();if(!candidate.process(input.data(),hc.data()+1,n))++failures;auto sc=Trace::snapshots;
   if(sb.size()!=sc.size())++failures;
   for(std::size_t i=0;i<sb.size()&&i<sc.size();++i){if(!eq(sb[i],sc[i]))++failures;states+=sb[i].size();}
   for(int j=0;j<n*factor;++j){float a=hb[j+1],b=hc[j+1];if(!std::isfinite(b))++poisonFailures;if(std::memcmp(&a,&b,4))++failures;++compared;std::uint32_t u;std::memcpy(&u,&b,4);hash=(hash^u)*1099511628211ull;float knee=.2f+.6f*float((pos*factor+j)%173)/173.f;hb[j+1]=clip(a,knee);hc[j+1]=clip(b,knee);}
   if(hc[0]!=12345||hc[n*factor+1]!=-12345)++poisonFailures;
   std::array<float,64> ob{},oc{};db.process(hb.data()+1,ob.data(),n*factor);dc.process(hc.data()+1,oc.data(),n*factor);
   if(std::memcmp(ob.data(),oc.data(),n*4))++failures;if(!eq(db.stateWords(),dc.stateWords()))++failures;
   states+=db.stateWords().size();outputs+=n;scratchStores+=n*factor;scratchReads+=n*factor;pos+=n;
  }
  // Deliberately contiguous destination is not a legal replacement for phase scatter.
  Trace bad;std::vector<float> phase;for(std::size_t k=0;k<upTaps.size();k+=factor)phase.push_back(upTaps[k]);bad.configure(phase,64);std::array<float,64> x{};std::array<float,512> y;y.fill(NAN);bad.processScattered(x.data(),y.data(),64,1);if(!std::isfinite(y[64]))++negative;
 }
 std::printf("{\"cases\":%d,\"high_rate_words_compared\":%llu,\"output_words_compared\":%llu,\"state_words_compared\":%llu,\"mismatches\":%d,\"poison_failures\":%d,\"negative_controls_detected\":%d,\"baseline_scratch_stores\":%llu,\"baseline_scratch_reads\":%llu,\"candidate_scratch_stores\":0,\"candidate_scratch_reads\":0,\"stream_fnv1a64\":\"%016llx\"}\n",cases,compared,outputs,states,failures,poisonFailures,negative,scratchStores,scratchReads,hash);
 return failures||poisonFailures||negative!=cases;
}
