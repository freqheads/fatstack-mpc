#define DSP_LAB_FIR_TRANSPORT_TEST_ACCESS
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
namespace dsp_lab { namespace runtime {
struct FirTransportTestAccess {
 static void naive(CmsisFirF32& d,const CmsisFirF32& s){
  std::fill(d.state_.begin(),d.state_.end(),0.f);
  std::copy_n(s.state_.begin(),std::min(d.state_.size(),s.state_.size()),d.state_.begin());
 }
 template<class K> static void naive(PolyphaseFirF32<K>& d,const PolyphaseFirF32<K>& s){
  for(std::size_t i=0;i<d.phases_.size();++i)naive(d.phases_[i],s.phases_[i%s.phases_.size()]);
 }
};
}}
#include "LimiterIsland-probe.h"
#include <cstdio>
#include <cinttypes>
#include <cstdarg>
void report(const char* fmt,...){va_list args;va_start(args,fmt);std::vfprintf(stdout,fmt,args);va_end(args);va_start(args,fmt);std::vfprintf(stderr,fmt,args);va_end(args);}
using I=FatstackLimiterIsland;using P=I::Path;using Access=dsp_lab::runtime::FirTransportTestAccess;
struct Score {unsigned words=0,different=0;double peak=0;std::uint64_t hash=14695981039346656037ull;
 void add(float a,float b){++words;if(std::memcmp(&a,&b,4))++different;peak=std::max(peak,std::abs(double(a)-b));unsigned char bytes[4];std::memcpy(bytes,&b,4);for(auto c:bytes){hash^=c;hash*=1099511628211ull;}}
};
int main(){unsigned checks=0,failures=0;auto check=[&](bool x){++checks;if(!x)++failures;};
 report("{\"cases\":[");bool comma=false;
 for(int from:{2,4})for(int sw:{64,128,256}){
  int to=from==2?4:2, epoch=sw==256?192:0;
  std::array<I::Frame,128> h{};
  auto fill=[&](int start,int count){for(int t=start;t<start+count;++t){auto& f=h[t&127];for(int c=0;c<2;++c)f.input[c]=t>=sw+64?0.:double(((t*(c?31:47)+c*13)%113)-56)/23.;f.knee=(t%37<13)?.61f:.93f;f.gain=1.;f.active=true;f.post=true;}};
  P src,ref,same,fresh,reset,divergent,naive,replay;
  src.configure(from);for(P* p:{&ref,&same,&fresh,&reset,&divergent,&naive,&replay})p->configure(to);
  // Divergent target has genuine FIR history before transport.
  fill(0,64);for(auto& f:h)for(auto& x:f.input)x=-x;divergent.render(h,0,64);fill(0,64);reset.render(h,0,64);reset.reset();
  for(int t=0;t<sw;t+=64){fill(t,64);if(t==192){src.reset();ref.reset();}src.render(h,t,64);ref.render(h,t,64);}
  for(int c=0;c<2;++c){
   check(!naive.up[c].canCopySignalStateFrom(src.up[c]));check(!naive.down[c].canCopySignalStateFrom(src.down[c]));
   check(!naive.up[c].copySignalStateFrom(src.up[c]));check(!naive.down[c].copySignalStateFrom(src.down[c]));
   Access::naive(naive.up[c],src.up[c]);Access::naive(naive.down[c],src.down[c]);
   check(same.up[c].canCopySignalStateFrom(ref.up[c]));check(same.up[c].copySignalStateFrom(ref.up[c]));check(same.down[c].copySignalStateFrom(ref.down[c]));
  }
  int first=std::max(epoch,sw-64);replay.reset();replay.render(h,first,sw-first);
  std::array<Score,6> s{};
  for(int t=sw;t<sw+256;t+=64){fill(t,64);ref.render(h,t,64);std::array<P*,6> candidates={&same,&fresh,&reset,&divergent,&naive,&replay};
   for(int j=0;j<6;++j){candidates[j]->render(h,t,64);for(int c=0;c<2;++c)for(int i=0;i<64;++i)s[j].add(ref.output[c][i],candidates[j]->output[c][i]);}}
  check(s[0].different==0);check(s[5].different==0);for(int j=1;j<5;++j)check(s[j].different>0);
  if(comma)report(",");comma=true;
  report("{\"from\":%d,\"to\":%d,\"switch\":%d,\"reset_epoch\":%d,\"replay_frames\":%d,\"scores\":{",from,to,sw,epoch,sw-first);
  const char* names[]={"same_factor_copy","fresh","reset","divergent","naive_prefix_zero_pad","target_replay"};
  for(int j=0;j<6;++j)report("%s\"%s\":{\"words\":%u,\"different\":%u,\"peak\":%.17g,\"output_fnv1a64\":\"%016" PRIx64 "\"}",j?",":"",names[j],s[j].words,s[j].different,s[j].peak,s[j].hash);
  report("}}");
 }
 report("],\"checks\":%u,\"failures\":%u}\n",checks,failures);return failures?1:0;
}
