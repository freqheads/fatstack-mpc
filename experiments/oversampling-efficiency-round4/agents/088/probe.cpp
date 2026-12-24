// Tiny diagnostic consumer; deliberately not a production plugin.
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include <cstdio>
#include <cstdint>
#include <cstring>
#ifndef VARIANT
#define VARIANT 0
#endif
using namespace dsp_lab::runtime;
#if VARIANT == 1
__attribute__((noinline))
#else
inline
#endif
float section(float x,float x1,float x2,float y1,float y2) {
#if VARIANT == 2
 constexpr auto policy=BiquadArithmetic::grouped;
#elif VARIANT == 3
 constexpr auto policy=BiquadArithmetic::fused;
#else
 constexpr auto policy=BiquadArithmetic::sequential;
#endif
 return biquadValue<policy,float>(x,.217583f,.327139f,.103937f,-.612731f,.213719f,x1,x2,y1,y2);
}
int main(){
 uint32_t rng=0x08807101u;
 float x1[2]={},x2[2]={},y1[2]={},y2[2]={},s[2]={};
 for(int n=0;n<24576;++n){
  if(n==12000)for(int c=0;c<2;++c)x1[c]=x2[c]=y1[c]=y2[c]=s[c]=0;
  for(int c=0;c<2;++c){
   rng=rng*1664525u+1013904223u;
   float x=n<32||n>=18000?0.0f:float(int32_t(rng)>>8)*0x1p-23f;
   float target=n<7000?.03125f:n<14000?.873123f:.217391f;
   s[c]=smooth<float,SmoothingForm::delta>(s[c],target,.013719f);
   float y=section(x*s[c],x1[c],x2[c],y1[c],y2[c]);
   x2[c]=x1[c];x1[c]=x*s[c];y2[c]=y1[c];y1[c]=y;
   std::fwrite(&y,sizeof(y),1,stdout);
  }
 }
}
