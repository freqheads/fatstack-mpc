#include "dsp_lab/runtime_stereo_fir_f32.hpp"
#include <cstdio>
#include <cstring>
#include <cmath>
using namespace dsp_lab::runtime;
int main(){unsigned mismatches=0,cases=0,words=0;unsigned seed=42;
for(unsigned taps:{1,7,33,129})for(unsigned stride:{1,2,4,8})for(unsigned count:{1,4,37,128,511}) {
 unsigned n=count*stride; std::vector<float> c(taps),l(n),r(n),a(n),b(n),x(n),y(n);
 for(unsigned k=0;k<taps;++k)c[k]=(int(k%7)-3)*0.03125f;
 StereoFirF32 pair;FirF32 left,right;pair.configure(c,n,stride);left.configure(c,n,stride);right.configure(c,n,stride);
 for(unsigned block=0;block<12;++block){
  if(block==7){pair.reset();left.reset();right.reset();}
  for(unsigned i=0;i<n;++i){seed=1664525*seed+1013904223;l[i]=(int(seed>>8)-8388608)*0x1p-23f;r[i]=block<3?l[i]:-l[i]*0.3f;if(block==5)l[i]=r[i]=(i%2?-0.f:0.f);if(block>8)l[i]=r[i]=0.f;}
  pair.process(l.data(),r.data(),a.data(),b.data(),n);left.process(l.data(),x.data(),n);right.process(r.data(),y.data(),n);
  for(unsigned i=0;i<n/stride;++i){mismatches+=std::memcmp(&a[i],&x[i],4)!=0;mismatches+=std::memcmp(&b[i],&y[i],4)!=0;words+=2;}
 }++cases;
}
StereoFirF32 p;p.configure({1.f},4);float a[4]={};unsigned invalid=(!p.process(nullptr,nullptr,nullptr,nullptr,0)) + p.process(a,a,a,a,4)+p.process(a,a,a,a,5);
printf("{\"cases\":%u,\"words\":%u,\"word_mismatches\":%u,\"invalid_contract_failures\":%u}\n",cases,words,mismatches,invalid);return mismatches||invalid;
}
