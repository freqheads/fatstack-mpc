#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
#include <cmath>
#include <limits>
#include "DynamicsMath.h"
#include <dsp_lab/runtime_smoothing.hpp>
#include "HighpassControl.h"
#include "Island.h"

int main(int argc,char**argv){
 const int rate=std::atoi(argv[1]);const long long total=120LL*rate;
 FatstackLimiterIsland p;p.prepare(64,rate);p.reset(3);
 FILE* f=std::fopen(argv[2],"wb");if(!f)return 2;
 std::uint64_t seed=2812345,inputHash=1469598103934665603ULL,kneeHash=inputHash;
 std::uint64_t audits=0,permits=0,lowerBad=0,falsePermit=0,currentKneeFalse=0,colorFalse=0,noHistoryFalse=0,wakeSlewBad=0,phaseBad=0,sourceOrdinarySlewBad=0;
 double minimumSlack=1.,maxWakeStep=0,largestStep=0;
 std::uint64_t actualCertifiedFrames=0;
 long long witnesses[4]={-1,-1,-1,-1};double witnessValues[4][4]={};
 float knee=.9f;std::uint64_t sleep=0;int ceiling=3,part=0;
 const float decay=fatstackHighpass::controlDecay(rate);
 auto hash=[&](auto value,std::uint64_t& h){const auto* b=reinterpret_cast<const unsigned char*>(&value);for(unsigned i=0;i<sizeof(value);++i){h^=b[i];h*=1099511628211ULL;}};
 auto reset=[&](){p.reset(ceiling);knee=.9f;sleep=0;};
 for(long long cursor=0;cursor<total;){
  if(cursor==45LL*rate||cursor==90LL*rate)reset();
  int count=std::min<long long>(part%3==0?1:part%3==1?37:64,total-cursor);
  for(long long event:{45LL*rate,90LL*rate})if(event>cursor)count=std::min<long long>(count,event-cursor);
  if(part%509==0)ceiling=1+(part/509)%3;
  p.begin(ceiling);
  double l[64],r[64],g[64];float k[64],z[64]={},ol[64],orr[64];
  // Color changes at original probe callback cadence, independently of sample rate.
  const float color=(part/127)%3==0?0.f:(part/127)%3==1?1.f:float(part%101)/100.f;
  const float target=.9f+.1f*color;
  const bool awake=(cursor/rate)%12<9;
  const float wake=dsp_lab::runtime::elapsedDecay(decay,sleep+1);
  if(awake)sleep=0;else sleep+=count;
  for(int n=0;n<count;++n){
   const float before=knee;
   if(awake)knee=dsp_lab::runtime::smooth<float,dsp_lab::runtime::SmoothingForm::fusedDecay,dsp_lab::runtime::Settle::stagnation>(knee,target,n==0?wake:decay);
   const double step=std::abs(double(knee)-before);largestStep=std::max(largestStep,step);
   const double ordinary=.1000001*(1.-double(decay))+2.*std::numeric_limits<float>::epsilon();
   if(step>ordinary)++sourceOrdinarySlewBad;
   if(n==0&&awake&&wake!=decay){maxWakeStep=std::max(maxWakeStep,step);if(step>ordinary){++wakeSlewBad;if(witnesses[3]<0){witnesses[3]=cursor+n;witnessValues[3][0]=step;witnessValues[3][1]=ordinary;witnessValues[3][2]=wake;witnessValues[3][3]=decay;}}}
   seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
   const double noise=double(seed&0xffff)/32767.5-1.;
   const long long frame=cursor+n;const int segment=(frame/rate)%10;
   const double amp=segment<3?.015:segment<6?.405:segment==6?1.4:segment==7?.425:segment==8?.1:0.;
   l[n]=awake?amp*noise:0.;r[n]=awake?amp*(.71*noise+.17):0.;
   // Sparse numerical boundary impulses exercise history after the peak disappears.
   if(awake&&frame%(rate/2)==0)l[n]=1.6;
   k[n]=knee;g[n]=1.;hash(l[n],inputHash);hash(r[n],inputHash);hash(k[n],kneeHash);
  }
  if(p.cursor>=80){
   double peak=0,currentPeak=0,minK=1.,slew=0,prev=0;bool first=true;
   auto observe=[&](double a,double b,float v){peak=std::max(peak,std::max(std::abs(a),std::abs(b)));minK=std::min(minK,double(v));if(!first)slew=std::max(slew,std::abs(double(v)-prev));first=false;prev=v;};
   for(auto t=p.cursor-80;t<p.cursor;++t){const auto& h=p.history[t&127];observe(h.input[0],h.input[1],h.knee);}
   for(int n=0;n<count;++n){observe(l[n],r[n],k[n]);currentPeak=std::max(currentPeak,std::max(std::abs(l[n]),std::abs(r[n])));}
   const double lo=std::max(double(.9f),std::nextafter(double(k[count-1])-(80+count-1)*slew,-INFINITY));
   ++audits;const bool truth=peak*p.interpolationBound<.98*minK,permit=peak*p.interpolationBound<.98*lo;
   permits+=permit;lowerBad+=lo>minK;falsePermit+=permit&&!truth;minimumSlack=std::min(minimumSlack,minK-lo);
   currentKneeFalse+=peak*p.interpolationBound<.98*k[count-1]&&!truth;
   colorFalse+=color>.5f&&!truth;
   noHistoryFalse+=currentPeak*p.interpolationBound<.98*minK&&!truth;
   bool wrong[3]={peak*p.interpolationBound<.98*k[count-1]&&!truth,color>.5f&&!truth,currentPeak*p.interpolationBound<.98*minK&&!truth};
   for(int i=0;i<3;++i)if(wrong[i]&&witnesses[i]<0){witnesses[i]=cursor;witnessValues[i][0]=peak;witnessValues[i][1]=minK;witnessValues[i][2]=k[count-1];witnessValues[i][3]=p.interpolationBound;}
   // Actual production phase expression, delayed16/15, all factors.
   for(int factor:{2,4,8})for(int n=0;n<count;++n){
    auto at=[&](int offset){if(offset>=0)return k[offset];return p.history[(p.cursor+offset)&127].knee;};
    const float a=at(n-16),b=at(n-15);
    for(int phase=0;phase<factor;++phase){const float v=float(double(a)+(double(b)-a)*double(phase)/factor);phaseBad+=double(v)<lo;}
   }
  }
#ifdef HAS_CERTIFIED_FRAMES
  auto fastBefore=p.certifiedFrames;
#endif
  p.capture(l,r,k,z,z,g,true,false,count);float* outs[]={ol,orr};p.copy(outs,count);
#ifdef HAS_CERTIFIED_FRAMES
  actualCertifiedFrames+=p.certifiedFrames-fastBefore;
#endif
  for(int n=0;n<count;++n){std::fwrite(ol+n,sizeof(float),1,f);std::fwrite(orr+n,sizeof(float),1,f);}
  cursor+=count;++part;
 }
 std::fclose(f);
 std::fprintf(stderr,"{\"actual_certified_frames\":%llu,\"negative_first_witnesses\":[",(unsigned long long)actualCertifiedFrames);
 for(int i=0;i<4;++i)std::fprintf(stderr,"%s{\"control\":%d,\"frame\":%lld,\"values\":[%.17g,%.17g,%.17g,%.17g]}",i?",":"",i,witnesses[i],witnessValues[i][0],witnessValues[i][1],witnessValues[i][2],witnessValues[i][3]);
 std::fprintf(stderr,"]}\n");
 std::printf("{\"rate\":%d,\"frames\":%lld,\"audits\":%llu,\"permits\":%llu,\"lower_bound_violations\":%llu,\"false_permits\":%llu,\"current_knee_false_permits\":%llu,\"color_only_false_permits\":%llu,\"no_history_false_permits\":%llu,\"wake_slew_violations\":%llu,\"ordinary_slew_violations\":%llu,\"phase_lower_bound_violations\":%llu,\"minimum_lower_slack\":%.17g,\"largest_knee_step\":%.17g,\"largest_wake_step\":%.17g,\"input_fnv1a\":\"%016llx\",\"knee_fnv1a\":\"%016llx\"}\n",rate,total,(unsigned long long)audits,(unsigned long long)permits,(unsigned long long)lowerBad,(unsigned long long)falsePermit,(unsigned long long)currentKneeFalse,(unsigned long long)colorFalse,(unsigned long long)noHistoryFalse,(unsigned long long)wakeSlewBad,(unsigned long long)sourceOrdinarySlewBad,(unsigned long long)phaseBad,minimumSlack,largestStep,maxWakeStep,(unsigned long long)inputHash,(unsigned long long)kneeHash);
}
