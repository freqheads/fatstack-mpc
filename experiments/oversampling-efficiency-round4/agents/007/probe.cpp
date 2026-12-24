#include <dsp_lab/runtime_constant_run_ring.hpp>
#include <array>
#include <limits>
#include <iostream>
#include <cstring>
#include <cstdint>
int main(){
 using Ring=dsp_lab::runtime::ConstantRunRing<float,128>;
 Ring tracker;std::array<float,128> history{};std::uint64_t index=0;
 std::uint64_t decisions=0,mismatch=0,staleAccepted=0,baselineReads=0,certificateReads=0,phaseWords=0,phaseMismatch=0,resets=0,constantDecisions=0;
 auto reset=[&](){tracker.reset();index=0;for(auto& v:history)v=.9f;for(int i=0;i<128;++i)tracker.append(.9f);index=128;++resets;};reset();
 for(int frame=0;frame<160000;++frame){if(frame&&frame%15991==0)reset();
  float v=.9f;int section=(frame/2000)%10;
  if(section==1)v=.3f+float(frame%700)*.0003f;
  if(section==2)v=(frame%2)?.4f:.9f;
  if(section==3&&frame%31==0)v=std::numeric_limits<float>::quiet_NaN();
  if(section==4&&frame%43==0)v=std::numeric_limits<float>::infinity();
  if(section==5)v=frame%2?0.f:-0.f;
  if(section==6)v=-.4f;
  if(section==7)v=frame%257==0?.8f:.9f;
  if(section==8)v=std::numeric_limits<float>::denorm_min();
  history[index%128]=v;tracker.append(v);++index;
  for(int count:{1,2,37,64}){
   // Last inclusive knee is already committed. Query physical delayed histories.
   auto end=index-1-16,begin=end-count;float first=history[begin%128];
   bool expected=first>0&&std::isfinite(first);++baselineReads;
   if(expected)for(int n=1;n<=count;++n){++baselineReads;if(history[(begin+n)%128]!=first){expected=false;break;}}
   float actualValue=-42;bool actual=tracker.positiveFiniteConstant(begin,end,actualValue);certificateReads+=2;++decisions;
   if(expected!=actual||(actual&&std::memcmp(&first,&actualValue,4)))++mismatch;
   if(actual)++constantDecisions;
   for(int factor:{2,4,8})for(int phase=0;phase<factor;++phase){
    float a=first,b=history[(begin+1)%128];
    float original=expected?first:float(double(a)+(double(b)-a)*double(phase)/factor);
    float proposed=actual?actualValue:float(double(a)+(double(b)-a)*double(phase)/factor);
    ++phaseWords;if(std::memcmp(&original,&proposed,4))++phaseMismatch;
   }
  }
  if(index>=256){float x;staleAccepted+=tracker.positiveFiniteConstant(index-129,index-128,x);}
 }
 std::cout<<"{\"decisions\":"<<decisions<<",\"classification_mismatches\":"<<mismatch<<",\"stale_accepts\":"<<staleAccepted<<",\"baseline_value_reads\":"<<baselineReads<<",\"certificate_endpoint_reads_upper_bound\":"<<certificateReads<<",\"phase_words\":"<<phaseWords<<",\"phase_word_mismatches\":"<<phaseMismatch<<",\"constant_decisions\":"<<constantDecisions<<",\"resets\":"<<resets<<"}\n";
 return mismatch||staleAccepted||phaseMismatch;
}
