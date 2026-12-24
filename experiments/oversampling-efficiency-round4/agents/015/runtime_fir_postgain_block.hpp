#pragma once
#include <cstddef>
#include <cstring>
namespace dsp_lab { namespace runtime {
// Always apply postMultiply(float,float), then the delayed double gain.
// No activity flag is accepted: ringing must receive the fixed post gain.
// Return true iff the double gain timeline was bitwise constant.
template<class PostMultiply>
inline bool firPostGainBlock(const float* left,const float* right,
 const double* delayedGain,float* outLeft,float* outRight,std::size_t count,
 float fixedPostGain,PostMultiply postMultiply) {
 if(!count)return true;
 bool constant=true;
 for(std::size_t n=1;n<count;++n)
  if(std::memcmp(delayedGain,delayedGain+n,sizeof(double))!=0){constant=false;break;}
 if(constant){
  const double gain=delayedGain[0];
  for(std::size_t n=0;n<count;++n){
   const double l=postMultiply(left[n],fixedPostGain);
   const double r=postMultiply(right[n],fixedPostGain);
   outLeft[n]=float(l*gain);outRight[n]=float(r*gain);
  }
 }else for(std::size_t n=0;n<count;++n){
  const double l=postMultiply(left[n],fixedPostGain);
  const double r=postMultiply(right[n],fixedPostGain);
  outLeft[n]=float(l*delayedGain[n]);outRight[n]=float(r*delayedGain[n]);
 }
 return constant;
}
}} // namespace dsp_lab::runtime
