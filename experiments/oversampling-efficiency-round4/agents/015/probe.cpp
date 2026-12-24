#include <dsp_lab/runtime_fir_postgain_block.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include "DynamicsMath.h"
#include "GuardbandCoefficients.h"
#include <array>
#include <cstdio>
#include <cstring>
#include <limits>
#include <cmath>
#include <algorithm>
static unsigned bits(float f){unsigned u;std::memcpy(&u,&f,4);return u;}
int main(){
 constexpr int N=4099;std::array<float,N>l{},r{},a{},b{};std::array<double,N>g{};
 unsigned long long words=0,bad=0,constant=0,varying=0,wrongGate=0,wrongGroup=0,nonfinite=0,tailWords=0;
 unsigned long long hash=1469598103934665603ULL;
 const float pg=fatstackMath::decibels(-.1f);
 for(int scenario=0;scenario<4;++scenario){
  if(scenario==0){
   std::array<float,N> in{};in[1024]=1.f;in[2047]=-1.f;
   auto ts=fatstackGuardband::taps(8);std::vector<float> taps(ts.begin(),ts.end());
   dsp_lab::runtime::CmsisFirF32 fir;fir.configure(taps,511);
   for(int pos=0;pos<N;pos+=511)if(!fir.process(in.data()+pos,l.data()+pos,std::min(511,N-pos)))return 2;
   for(int n=0;n<N;++n)r[n]=-l[n];
  }else{
   const float x[]={0.f,-0.f,.1f,-.1f,.99999f,-.99999f,32.f,-32.f,std::numeric_limits<float>::denorm_min(),-std::numeric_limits<float>::denorm_min(),std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()};
   for(int n=0;n<N;++n){l[n]=x[n%13];r[n]=x[(n*7+3)%13];}
  }
  for(int gainMode=0;gainMode<4;++gainMode){
   const double gains[]={0.,-0.,1.,-1.,.1234567890123,1e-300,1e300,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()};
   for(int n=0;n<N;++n)g[n]=gainMode==0?1.234567890123:gainMode==1?gains[(n/512)%9]:gainMode==2?gains[n%9]:gains[(n/31)%9];
   for(int cb:{1,37,128,511}){
    for(int pos=0;pos<N;pos+=cb){int count=std::min(cb,N-pos);
     bool c=dsp_lab::runtime::firPostGainBlock(l.data()+pos,r.data()+pos,g.data()+pos,a.data()+pos,b.data()+pos,count,pg,fatstackDynamics::multiply);constant+=c;varying+=!c;
    }
    for(int n=0;n<N;++n)for(int c=0;c<2;++c){float x=c?r[n]:l[n];float got=c?b[n]:a[n];
     const double y=fatstackDynamics::multiply(x,pg);float ref=float(y*g[n]);
     ++words;bad+=bits(ref)!=bits(got);nonfinite+=!std::isfinite(ref);hash=(hash^bits(got))*1099511628211ULL;
     // Missing original activity flags must never skip gain on FIR tails.
     float wrong=float(double(x)*g[n]);wrongGate+=bits(ref)!=bits(wrong);
     float regroup=float(double(x)*(double(pg)*g[n]));wrongGroup+=bits(ref)!=bits(regroup);
     if(scenario==0 && n!=1024 && n!=2047 && x!=0.f){++tailWords;}
    }
   }
  }
 }
 bool zero=dsp_lab::runtime::firPostGainBlock(nullptr,nullptr,nullptr,nullptr,nullptr,0,pg,fatstackDynamics::multiply);
 std::printf("{\"words\":%llu,\"mismatches\":%llu,\"constant_blocks\":%llu,\"varying_blocks\":%llu,\"wrong_activity_gate_mismatches\":%llu,\"regrouped_gain_mismatches\":%llu,\"nonfinite_words\":%llu,\"actual_fir_tail_words\":%llu,\"zero_count_ok\":%s,\"output_fingerprint\":\"%016llx\"}\n",words,bad,constant,varying,wrongGate,wrongGroup,nonfinite,tailWords,zero?"true":"false",hash);
 return bad || !zero || !wrongGate || !wrongGroup || !tailWords;
}
