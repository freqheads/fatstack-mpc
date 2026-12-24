#include <dsp_lab/runtime_neon_bounded_symmetric_fir.hpp>
#include "src/GuardbandCoefficients.h"
#include <cstdio>
#if !defined(__ARM_NEON)
#error This native validation requires actual NEON compilation
#endif
#include <cfloat>
#include <cassert>
using dsp_lab::runtime::NeonBoundedSymmetricFirF32;
int main(){
 NeonBoundedSymmetricFirF32 empty,empty2;assert(!empty.copySignalStateFrom(empty2));assert(!empty.process(nullptr,nullptr,0));
 // Sweep short vector remainders, both even/odd tap counts, all legal strides.
 int tailcases=0;
 for(int taps=1;taps<28;++taps)for(int stride:{1,2,4}){
  std::vector<float>b(taps);for(int k=0;k<(taps+1)/2;++k)b[k]=b[taps-1-k]=float(.01*(k+1));
  NeonBoundedSymmetricFirF32 a,c;a.configure(b,64,stride);c.configure(b,64,stride);
  assert(a.process(nullptr,nullptr,0));float x[64],p[64],q[64];for(int k=0;k<64;++k)x[k]=float(.9*std::sin(k*.13));
  assert(!a.process(x,p,65));if(stride>1)assert(!a.process(x,p,1));
  for(int n=stride;n<=64;n+=stride){a.reset();c.reset();assert(a.process(x,p,n));assert(c.copySignalStateFrom(a));assert(a.process(x,p,n));assert(c.process(x,q,n));for(int k=0;k<n/stride;++k)assert(p[k]==q[k]);++tailcases;}
  a.reset();c.reset();a.reserve(128);c.reserve(128);assert(c.copySignalStateFrom(a));
 }
 // Whole-block gate includes a decimation tail, then retained bad history.
 NeonBoundedSymmetricFirF32 tail;tail.configure({.1f,.1f,.1f,.1f,.1f,.1f,.1f,.1f,.1f},8,4);
 float tx[8]={0,0,0,2,0,0,0,0},ty[2];assert(tail.process(tx,ty,8));assert(tail.fallbackBlocks()==1);
 float tz[8]={0};assert(tail.process(tz,ty,8));assert(tail.fallbackBlocks()==2);assert(tail.process(tz,ty,8));assert(tail.fastBlocks()==1);
 NeonBoundedSymmetricFirF32 nf;nf.configure({.25f,.25f},2);float ni[2]={std::numeric_limits<float>::quiet_NaN(),0},ny[2];nf.process(ni,ny,2);assert(std::isnan(ny[0])&&nf.fallbackBlocks()==1);nf.process(tz,ny,2);assert(nf.fastBlocks()==1&&std::isfinite(ny[0]));
 // Bitwise signed-zero mismatch must disqualify symmetric path.
 NeonBoundedSymmetricFirF32 asym;asym.configure({0.f,-0.f},2);float az[2]={0,0},ao[2];assert(asym.process(az,ao,2));assert(asym.fastBlocks()==0);
 float max=FLT_MAX;volatile float v=max;float negative=(v+v)*.25f;assert(std::isinf(negative));
 NeonBoundedSymmetricFirF32 f;f.configure({.25f,.25f},2);float a[2]={max,max},y[2];f.process(a,y,2);assert(std::isfinite(y[1])&&f.fallbackBlocks()==1);
 float zero[2]={0,0};f.process(zero,y,2);assert(f.fallbackBlocks()==2);f.process(zero,y,2);assert(f.fastBlocks()==1);
 NeonBoundedSymmetricFirF32 c;c.configure({.25f,.25f},2);assert(c.copySignalStateFrom(f));c.reserve(4);c.reset();
 int tests=0;double peak=0;
 for(int factor:{2,4,8}){auto taps=fatstackGuardband::taps(factor);std::vector<float>b(taps.begin(),taps.end());NeonBoundedSymmetricFirF32 g;dsp_lab::runtime::FirF32 ref;g.configure(b,512,factor);ref.configure(b,512,factor);std::vector<float> x(512),p(256),q(256);
  for(int block=0;block<12;++block){for(int i=0;i<512;++i)x[i]=block<8?float(.99*std::sin((i+block*512)*.731)):0;g.process(x.data(),p.data(),512);ref.process(x.data(),q.data(),512);for(int i=0;i<512/factor;++i)peak=std::max(peak,std::abs(double(p[i])-q[i]));++tests;}assert(g.fastBlocks()==12);
 }
 printf("{\"tail_cases\":%d,\"blocks\":%d,\"peak_vs_ordered\":%.17g,\"overflow_fallback\":true,\"history_fallback\":true}\n",tailcases,tests,peak);
}
