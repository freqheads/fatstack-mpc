// SPDX-License-Identifier: MIT
#pragma once
#include <cstddef>
namespace dsp_lab::runtime {
// The callbacks preserve caller-selected clipping and Float multiplication.
// Active/post are block invariants, dispatched once, not per sample/channel.
template<bool Active,bool Post,class Clip,class Multiply>
inline void stereoNativeBlockImpl(const double* left,const double* right,
 const float* knees,const double* gains,float* outL,float* outR,std::size_t count,
 float postGain,Clip clip,Multiply multiply) {
 for(std::size_t n=0;n<count;++n){
  const double clippedL=Active?clip(float(left[n]),knees[n]):left[n];
  const double clippedR=Active?clip(float(right[n]),knees[n]):right[n];
  const double postL=Post?multiply(float(clippedL),postGain):clippedL;
  const double postR=Post?multiply(float(clippedR),postGain):clippedR;
  outL[n]=float(postL*gains[n]);outR[n]=float(postR*gains[n]);
 }
}
template<class Clip,class Multiply>
inline void stereoNativeBlock(const double* left,const double* right,
 const float* knees,const double* gains,float* outL,float* outR,std::size_t count,
 bool active,bool post,float postGain,Clip clip,Multiply multiply) {
 if(active){if(post)stereoNativeBlockImpl<true,true>(left,right,knees,gains,outL,outR,count,postGain,clip,multiply);
 else stereoNativeBlockImpl<true,false>(left,right,knees,gains,outL,outR,count,postGain,clip,multiply);}
 else {if(post)stereoNativeBlockImpl<false,true>(left,right,knees,gains,outL,outR,count,postGain,clip,multiply);
 else stereoNativeBlockImpl<false,false>(left,right,knees,gains,outL,outR,count,postGain,clip,multiply);}
}
} // namespace dsp_lab::runtime
