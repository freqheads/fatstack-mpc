#include "PathProbe.hpp"
#include <iostream>
#include <cstring>
#include <cstdint>
int main(){
 unsigned long mismatches=0, wrongMismatch=0, shares=0,afterDivergence=0,resetShares=0,zeroRejected=0; unsigned long long digest=1469598103934665603ULL;
 for(int factor:{2,4,8})for(int block:{1,37,64}){
  FatstackLimiterIsland::Path candidate,control,wrong;
  candidate.configure(factor); control.configure(factor);wrong.configure(factor);
  candidate.reset();control.reset();wrong.reset();
  std::array<FatstackLimiterIsland::Frame,128> h{};
  for(int start=0;start<512;){
   if(start==256){candidate.reset();control.reset();wrong.reset();}
   int count=std::min({block,512-start,(start<64?64-start:start<256?256-start:512-start)});
   for(int n=0;n<count;n++){int t=start+n;auto &f=h[t&127];f.knee=.75f;float x=t%11==0?.13f:0.f;f.input[0]=f.input[1]=x;
    if(t==64){f.input[0]=1.2;f.input[1]=-.8;} // persistent FIR divergence followed by equal samples
    if(t==384){f.input[0]=0.;f.input[1]=-0.;} // exact signed-zero rejection
   }
   control.equality.invalidate();wrong.equality.resetAfterPairedStateReset(); // deliberately invalid negative control
   auto before=candidate.sharedFrames;
   candidate.render(h,start,count);control.render(h,start,count);wrong.render(h,start,count);
   auto delta=candidate.sharedFrames-before;shares+=delta;
   if(start>=64&&start<256)afterDivergence+=delta;
   if(start>=256&&start<384)resetShares+=delta;
   if(start<=384&&start+count>384&&!candidate.equality.valid())zeroRejected++;
   for(int c=0;c<2;c++)for(int n=0;n<count;n++){
    uint32_t a,b,w;std::memcpy(&a,&candidate.output[c][n],4);std::memcpy(&b,&control.output[c][n],4);std::memcpy(&w,&wrong.output[c][n],4);
    mismatches+=a!=b;wrongMismatch+=w!=b;digest=(digest^a)*1099511628211ULL;
   }
   start+=count;
  }
 }
 std::cout<<"{\"exact_mismatches\":"<<mismatches<<",\"naive_rejoin_mismatches\":"<<wrongMismatch<<",\"shared_frames\":"<<shares<<",\"shared_after_divergence_before_reset\":"<<afterDivergence<<",\"shared_after_reset\":"<<resetShares<<",\"signed_zero_rejections\":"<<zeroRejected<<",\"output_fnv1a64\":"<<digest<<"}\n";
 return mismatches||!wrongMismatch||afterDivergence||!resetShares||zeroRejected!=9;
}
