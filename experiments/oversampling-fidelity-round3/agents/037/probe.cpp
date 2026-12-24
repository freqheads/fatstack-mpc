#include <dsp_lab/runtime_bounded_symmetric_fir.hpp>
#include "src/GuardbandCoefficients.h"
#include <cstdio>
#include <cfloat>
#include <cassert>
using dsp_lab::runtime::BoundedSymmetricFirF32;
int main(){
 float max=FLT_MAX;volatile float v=max;float negative=(v+v)*.25f;assert(std::isinf(negative));
 BoundedSymmetricFirF32 f;f.configure({.25f,.25f},2);float a[2]={max,max},y[2];f.process(a,y,2);assert(std::isfinite(y[1])&&f.fallbackBlocks()==1);
 float zero[2]={0,0};f.process(zero,y,2);assert(f.fallbackBlocks()==2);f.process(zero,y,2);assert(f.fastBlocks()==1);
 BoundedSymmetricFirF32 c;c.configure({.25f,.25f},2);assert(c.copySignalStateFrom(f));c.reserve(4);c.reset();
 int tests=0;double peak=0;
 for(int factor:{2,4,8}){auto taps=fatstackGuardband::taps(factor);std::vector<float>b(taps.begin(),taps.end());BoundedSymmetricFirF32 g;dsp_lab::runtime::FirF32 ref;g.configure(b,512,factor);ref.configure(b,512,factor);std::vector<float> x(512),p(256),q(256);
  for(int block=0;block<12;++block){for(int i=0;i<512;++i)x[i]=block<8?float(.99*std::sin((i+block*512)*.731)):0;g.process(x.data(),p.data(),512);ref.process(x.data(),q.data(),512);for(int i=0;i<512/factor;++i)peak=std::max(peak,std::abs(double(p[i])-q[i]));++tests;}assert(g.fastBlocks()==12);
 }
 printf("{\"blocks\":%d,\"peak_vs_ordered\":%.17g,\"overflow_fallback\":true,\"history_fallback\":true}\n",tests,peak);
}
