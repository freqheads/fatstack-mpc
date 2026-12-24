#include <dsp_lab/runtime_fir_f32.hpp>
#include "baseline.hpp"
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
#include <vector>
int main(){unsigned cases=0;float maxError=0;
 for(int taps:{1,2,3,4,5,33,65,257})for(unsigned stride:{1,2,4,8}){
  std::vector<float> h(taps);for(int k=0;k<(taps+1)/2;++k)h[k]=h[taps-1-k]=float((k%7)-3)*.001f;
  dsp_lab::runtime::FirF32 f;dsp_lab::runtime::BaselineFirF32 b;f.configure(h,64,stride);b.configure(h,64,stride);
  float x[64],y[64],z[64];for(int block=0;block<5;++block){for(int n=0;n<64;++n)x[n]=float(((n+17*block)%31)-15)*.03125f;assert(f.process(x,y,64)&&b.process(x,z,64));for(unsigned n=0;n<64/stride;++n){float e=std::abs(y[n]-z[n]);maxError=std::max(maxError,e);assert(e<1e-5f);}}
  f.reset();b.reset();f.reserve(128);b.reserve(128);for(float& a:x)a=0;assert(f.process(x,y,64)&&b.process(x,z,64));for(unsigned n=0;n<64/stride;++n)assert(y[n]==0&&z[n]==0);++cases;
 }
 dsp_lab::runtime::FirF32 f;dsp_lab::runtime::BaselineFirF32 b;f.configure({.25f,.25f},2);b.configure({.25f,.25f},2);float x[2]={std::numeric_limits<float>::max(),std::numeric_limits<float>::max()},y[2],z[2];f.process(x,y,2);b.process(x,z,2);assert(std::isinf(y[1])&&std::isfinite(z[1]));std::cout<<"{\"contracts\":"<<cases<<",\"max_error\":"<<maxError<<",\"finite_overflow_negative_control\":true}\n";
}
