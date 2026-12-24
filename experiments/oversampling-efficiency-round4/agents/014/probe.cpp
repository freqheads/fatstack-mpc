#include <dsp_lab/runtime_stereo_native_block.hpp>
#include "DynamicsMath.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <limits>
#include <cmath>
static float original(double x,float knee,double gain,bool active,bool post,float pg){
 const double clipped=active?fatstackDynamics::softClip(float(x),knee):x;
 const double y=post?fatstackDynamics::multiply(float(clipped),pg):clipped;
 return float(y*gain);
}
static unsigned bits(float f){unsigned v;std::memcpy(&v,&f,4);return v;}
int main(){
 constexpr int N=32771;std::array<double,N> l,r,g;std::array<float,N> k,a,b;
 const double inputs[]={0.,-0.,.1,-.1,.9,-.9,1.,-1.,32.,-32.,1e-310,-1e-310,1e300,-1e300,std::numeric_limits<double>::infinity(),-std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()};
 const float knees[]={0.f,-0.f,.1f,.9f,1.f,-.2f,1.2f,std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity(),std::numeric_limits<float>::denorm_min()};
 const double gains[]={0.,-0.,1.,-1.,.01,1.234567890123,1e300,1e-300,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()};
 for(int n=0;n<N;++n){l[n]=inputs[n%17];r[n]=inputs[(n*7+3)%17];k[n]=knees[(n/17)%10];g[n]=gains[(n/170)%10];}
 const float pg=fatstackMath::decibels(-.1f);std::uint64_t words=0,mismatch=0,negative=0,blocks=0,nonfinite=0,zeros=0,hash=1469598103934665603ULL;
 for(int active=0;active<2;++active)for(int post=0;post<2;++post)for(int cb:{1,37,128,511}){
  for(int pos=0;pos<N;pos+=cb){int count=std::min(cb,N-pos);++blocks;
   dsp_lab::runtime::stereoNativeBlock(l.data()+pos,r.data()+pos,k.data()+pos,g.data()+pos,a.data()+pos,b.data()+pos,count,bool(active),bool(post),pg,fatstackDynamics::softClip,fatstackDynamics::multiply);
  }
  for(int n=0;n<N;++n)for(int c=0;c<2;++c){float got=c?b[n]:a[n];double x=c?r[n]:l[n];float ref=original(x,k[n],g[n],active,post,pg);mismatch+=bits(got)!=bits(ref);++words;nonfinite+=!std::isfinite(ref);zeros+=ref==0.f;hash=(hash^bits(got))*1099511628211ULL;
   if(post){double cl=active?fatstackDynamics::softClip(float(x),k[n]):x;float wrong=float(cl*(double(pg)*g[n]));negative+=bits(wrong)!=bits(ref);}
  }
 }
 dsp_lab::runtime::stereoNativeBlock(nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,0,false,false,pg,fatstackDynamics::softClip,fatstackDynamics::multiply);
 std::printf("{\"words\":%llu,\"mismatches\":%llu,\"regrouped_gain_negative_mismatches\":%llu,\"blocks\":%llu,\"nonfinite_words\":%llu,\"zero_words\":%llu,\"output_word_fingerprint\":\"%016llx\"}\n",words,mismatch,negative,blocks,nonfinite,zeros,hash);
 return mismatch?1:0;
}
