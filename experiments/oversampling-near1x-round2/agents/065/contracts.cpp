#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <cassert>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <new>
static unsigned allocations=0;void* operator new(std::size_t n){++allocations;if(auto p=std::malloc(n))return p;throw std::bad_alloc();}void operator delete(void*p)noexcept{std::free(p);}void operator delete(void*p,std::size_t)noexcept{std::free(p);}
int main(){unsigned cases=0;for(unsigned stride:{1u,2u,4u,8u})for(int taps:{1,3,33,65,257})for(int blocks:{0,1,3}){
 dsp_lab::runtime::CmsisFirF32 a,b;std::vector<float> c(taps);for(int i=0;i<taps;++i)c[i]=float(i+1)/float(taps*taps);a.configure(c,512,stride);b.configure(c,512,stride);
 float history[1536],x[512],y[512],z[512];for(int i=0;i<1536;++i)history[i]=float(i%31-15)/32;for(int i=0;i<512;++i)x[i]=float(i%7-3)/8;
 for(int i=0;i<blocks;++i)assert(a.process(history+i*512,y,512));unsigned n=allocations;assert(b.primeHistory(history,blocks*512));assert(n==allocations);assert(!b.primeHistory(nullptr,1));assert(a.process(x,y,512));assert(b.process(x,z,512));assert(std::memcmp(y,z,512/stride*sizeof(float))==0);a.reset();assert(b.process(x,z,512));++cases;
 }printf("%u exact CMSIS history contracts; no allocations in prime; invalid input rejected\n",cases);}
