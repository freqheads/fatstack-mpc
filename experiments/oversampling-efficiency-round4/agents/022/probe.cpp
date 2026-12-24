#include <dsp_lab/runtime_prepared_ceiling_bank.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include "DynamicsMath.h"
#include <cstdio>
#include <cstdlib>
#include <new>
#include <cstring>
#include <cmath>
#include <stdexcept>
static unsigned long allocations=0;static bool track=false;
void* operator new(std::size_t n){if(track)++allocations;if(auto p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}void operator delete(void* p,std::size_t)noexcept{std::free(p);}
struct Path {
 using K=dsp_lab::runtime::CmsisFirF32;
 int factor;std::array<dsp_lab::runtime::PolyphaseFirF32<K>,2> up;std::array<K,2> down;
 dsp_lab::runtime::HermiteTanhBlock<512> clip;
 explicit Path(int f):factor(f){auto t=fatstackGuardband::taps(f);std::vector<float>d(t.begin(),t.end()),u=d;for(auto&v:u)v=float(double(v)*f);for(int c=0;c<2;++c){up[c].configure(u,f,64);down[c].configure(d,64*f,f);}}
 void reset()noexcept{for(int c=0;c<2;++c){up[c].reset();down[c].reset();}}
 void process(const float in[2][64],float out[2][64],int n,float knee,double gain){for(int c=0;c<2;++c){float hi[512];up[c].process(in[c],hi,n);clip.softClip(hi,n*factor,knee);down[c].process(hi,out[c],n*factor);for(int i=0;i<n;++i){const float y=fatstackDynamics::multiply(out[c][i],fatstackMath::decibels(-.1f));out[c][i]=float(double(y)*gain);}}}
 std::size_t bytes()const{std::size_t b=sizeof(*this);for(int c=0;c<2;++c)b+=up[c].storageBytes()+down[c].storageBytes();return b;}
};
using Bank=dsp_lab::runtime::PreparedCeilingBank<Path,3>;
static unsigned long checks=0,fail=0,words=0,invalid=0,callbackAllocations=0;
void check(bool p){++checks;if(!p)++fail;}
int main(){
 auto builder=[](std::size_t i){return std::make_unique<Path>(2<<i);};
 unsigned long setup[4]{};std::size_t storage[4]{};
 for(int ceiling=0;ceiling<4;++ceiling){Bank b;allocations=0;track=true;check(b.prepareThrough(ceiling,builder));track=false;setup[ceiling]=allocations;check(b.readyCount()==std::size_t(ceiling));for(int i=0;i<ceiling;++i)storage[ceiling]+=b.get(i)->bytes();}
 Bank lazy,eager;check(eager.prepareThrough(3,builder));check(lazy.prepareThrough(1,builder));check(lazy.select(0));
 allocations=0;track=true;check(!lazy.select(2));check(lazy.selected()==lazy.get(0));check(!lazy.select(3));check(!lazy.select(std::size_t(-1)));check(!lazy.prepareThrough(4,builder));track=false;callbackAllocations+=allocations;invalid+=4;
 // Failure leaves existing selection usable; partial additions documented.
 check(!lazy.prepareThrough(2,[](std::size_t){return std::unique_ptr<Path>{};}));check(lazy.selected()==lazy.get(0));++invalid;
 check(lazy.prepareThrough(3,builder));
 float in[2][64]{},a[2][64]{},b[2][64]{};unsigned resets=0,switches=0;
 for(int block=0;block<1200;++block){int index=(block/83)%3,n=block%3==0?1:block%3==1?37:64;
  if(block%127==0){lazy.reset();eager.reset();++resets;}
  for(int c=0;c<2;++c)for(int i=0;i<n;++i){const int k=block*64+i;in[c][i]=block>1050?0.f:float(std::sin(double(k)*(c?.371:.193))*(block%7?.03:2.));if(k%97==0)in[c][i]=c?-0.f:0.f;}
  float knee=block%9==0?.23f:.9f;double gain=block%11==0?.71:1.;
  allocations=0;track=true;check(lazy.select(index));check(eager.select(index));lazy.selected()->process(in,a,n,knee,gain);eager.selected()->process(in,b,n,knee,gain);track=false;callbackAllocations+=allocations;++switches;
  for(int c=0;c<2;++c)for(int i=0;i<n;++i){check(std::memcmp(&a[c][i],&b[c][i],4)==0);++words;}
 }
 // Negative: doing missing setup in callback DOES allocate.
 Bank unsafe;allocations=0;track=true;check(unsafe.prepareThrough(3,builder));track=false;auto unsafeAllocations=allocations;check(unsafeAllocations>0);check(callbackAllocations==0);
 std::fprintf(stderr,"{\"checks\":%lu,\"failures\":%lu,\"words\":%lu,\"invalid_rejections\":%lu,\"callback_allocations\":%lu,\"unsafe_callback_setup_allocations\":%lu,\"setup_allocations\":[%lu,%lu,%lu,%lu],\"path_storage_bytes\":[%zu,%zu,%zu,%zu],\"resets\":%u,\"switches\":%u}\n",checks,fail,words,invalid,callbackAllocations,unsafeAllocations,setup[0],setup[1],setup[2],setup[3],storage[0],storage[1],storage[2],storage[3],resets,switches);
 std::printf("%lu %lu %lu\n",checks,fail,words);return fail?1:0;
}
