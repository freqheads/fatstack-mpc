#include <dsp_lab/runtime_frame_activity_cache.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include "DynamicsMath.h"
#include "GuardbandCoefficients.h"
#include <array>
#include <cstdio>
#include <cstring>
#include <algorithm>
struct Meta {bool active=false,post=false; double gain=1.;};
unsigned bits(float f){unsigned u;std::memcpy(&u,&f,4);return u;}
int main(){
 constexpr int N=1027;std::array<float,N> in{},fir{};in[31]=1;in[512]=-1;
 auto ts=fatstackGuardband::taps(8);std::vector<float> taps(ts.begin(),ts.end());
 dsp_lab::runtime::CmsisFirF32 filter;filter.configure(taps,511);
 for(int p=0;p<N;p+=511)if(!filter.process(in.data()+p,fir.data()+p,std::min(511,N-p)))return 2;
 const float pg=fatstackMath::decibels(-.1f);unsigned long long words=0,bad=0,negative=0,ringing=0,misses=0,stale=0,hash=1469598103934665603ULL;
 for(int cb:{1,37,128,511}){
  dsp_lab::runtime::FrameActivityCache<Meta,128> cache;
  for(int p=0;p<N;p+=cb){int end=std::min(N,p+cb);
   // Streaming publication: only completed frame's metadata is visible. Thus a
   // large callback does not overwrite a still-pending delayed frame's slot.
   for(int n=p;n<end;++n){
    if(cache.find(1,n))++bad;else ++misses;
    Meta m{(n/cb)%2==0,(n/cb)%2==0,1.+double(n%19)*.001};cache.publish(1,n,&m,1);
    auto got=cache.find(1,n);if(!got||got->active!=m.active||got->post!=m.post||got->gain!=m.gain)++bad;
    {Meta startup{};auto delayed=n>=32?cache.find(1,n-32):&startup;if(!delayed){++bad;continue;}
     for(int c=0;c<2;++c){float x=c?-fir[n]:fir[n];
      float reference=float(double(fatstackDynamics::multiply(x,pg))*delayed->gain);
      float out=dsp_lab::runtime::firFramePost(x,pg,delayed->gain,fatstackDynamics::multiply);
      // Corrupting activity metadata alone must not affect real FIR output.
      Meta flipped=*delayed;flipped.active=!flipped.active;flipped.post=!flipped.post;
      float flip=dsp_lab::runtime::firFramePost(x,pg,flipped.gain,fatstackDynamics::multiply);
      ++words;bad+=bits(out)!=bits(reference)||bits(flip)!=bits(reference);hash=(hash^bits(out))*1099511628211ULL;
      float fault=float(double(delayed->post?fatstackDynamics::multiply(x,pg):x)*delayed->gain);
      negative+=bits(fault)!=bits(reference);ringing+=x!=0&&in[n]==0;
     }
    }
    if(n>=128){if(cache.find(1,n-128))++bad;else ++stale;}
   }
  }
  if(cache.find(2,N-1))++bad;else ++misses;
  cache.reset();for(int n=N-128;n<N;++n)if(cache.find(1,n))++bad;else ++misses;
  // An intentionally unpublished pending suffix must not appear after reset.
  Meta m{};cache.publish(2,0,&m,1);if(cache.find(2,1)||cache.find(1,0))++bad;
 }
 float witness=.0884833112359047f;float right=dsp_lab::runtime::firFramePost(witness,pg,1.,fatstackDynamics::multiply);
 std::printf("{\"words\":%llu,\"mismatches\":%llu,\"negative_gate_mismatches\":%llu,\"ringing_words\":%llu,\"miss_checks\":%llu,\"stale_checks\":%llu,\"w087_input\":%.17g,\"w087_corrected\":%.17g,\"w087_fault_difference\":%.17g,\"fingerprint\":\"%016llx\"}\n",words,bad,negative,ringing,misses,stale,double(witness),double(right),double(witness-right),hash);
 return bad||!negative||!ringing;
}
