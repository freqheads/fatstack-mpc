// Deterministic numeric contract example; no music or audio files.
#include <dsp_lab/runtime_bounded_sparse_composition.hpp>
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <array>
#include <cassert>
#include <cstdlib>
#include <new>
#include <iostream>
#include <type_traits>
static std::size_t allocations=0;
void* operator new(std::size_t n){++allocations;if(void*p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void*p)noexcept{std::free(p);}
void operator delete[](void*p)noexcept{std::free(p);}
void operator delete(void*p,std::size_t)noexcept{std::free(p);}
void operator delete[](void*p,std::size_t)noexcept{std::free(p);}
using namespace dsp_lab::runtime;
static unsigned checks=0;
static void check(bool value){assert(value);++checks;}
int main(){
 static_assert(!std::is_copy_constructible<BoundedSparseComposition>::value);
 // Partial windows, tie eviction, ordinary value copy and reset.
 MonotonicWindow<int,3> w;check(w.push(4)==4);check(w.push(4)==4);
 auto wc=w;check(w.push(1)==4);check(w.push(0)==4);check(w.push(-1)==1);
 check(wc.push(9)==9);w.reset();check(w.push(-7)==-7);
 MonotonicWindow<int,1,std::less_equal<int>> one;
 check(one.push(8)==8);check(one.push(-3)==-3);
 unsigned sparseOutputs=0,compositionOutputs=0;
 for(unsigned factor:{1u,2u,3u,4u,8u,11u})for(unsigned taps:{1u,3u,17u,67u}){
  std::vector<float>b(taps);for(unsigned j=0;j<taps;++j)b[j]=float(int(j%7)-3)/16;
  const auto original=b;
  SparseEventDecimator a,c;a.configure(b,factor);c.configure(b,factor);
  b.assign(taps,99); // configure owns its own coefficient copy.
  std::array<float,4096> history{};
  const auto before=allocations;
  for(unsigned n=0;n<history.size();++n){
   if(n==2111){a.reset();history.fill(0);}
   const unsigned age=n>=2111?n-2111:n;
   const float residual=n%7?float(int(n%11)-5)/8:0;history[n]=residual;
   float output=-123;const bool emitted=a.push(residual,output);
   check(emitted==(age%factor==0));
   if(emitted){float expected=0;for(unsigned k=0;k<taps&&k<=age;++k)expected+=history[n-k]*original[k];check(output==expected);++sparseOutputs;}
   else check(output==-123);
   if(n==1234){check(c.copySignalStateFrom(a));check(c.events()==0);}
   else if(n>1234&&n<2111){float other=-123;check(c.push(residual,other)==emitted);check(other==output);}
  }
  check(allocations==before);
 }
 for(unsigned factor:{1u,2u,3u,4u,8u,11u}){
  // U is zero insertion, D a high-rate delay of 2*factor samples.
  // Thus G is a base-rate delay of 2 frames. Output must be clipped[n-2].
  std::vector<float>d(2*factor+1,0),g(3,0);d.back()=g.back()=1;
  BoundedSparseComposition a,c;a.configure(d,g,factor,1);c.configure(d,g,factor,1);
  std::array<float,64> input{},prepared{};
  std::array<float,2> delayed{};unsigned pos=0;const auto before=allocations;
  check(a.prepareLinear(nullptr,nullptr,0));
  check(!a.prepareLinear(nullptr,prepared.data(),1));
  check(!a.prepareLinear(input.data(),prepared.data(),65));
  for(unsigned batch=0;batch<40;++batch){
   if(batch==20){a.reset();delayed.fill(0);pos=0;}
   unsigned count=1+(batch*37)%64;
   for(unsigned n=0;n<count;++n)input[n]=float(int((batch*64+n)%17)-8)/16;
   check(a.prepareLinear(input.data(),prepared.data(),count));
   for(unsigned n=0;n<count;++n){
    std::array<float,11>up{},clip{};up[0]=input[n];clip[0]=input[n]>.25f?input[n]*.5f:input[n];
    const float expected=delayed[pos];delayed[pos]=clip[0];pos=(pos+1)%2;
    const float y=a.processPrepared(input[n],up.data(),clip.data(),1,prepared[n]);check(y==expected);++compositionOutputs;
   }
   check(c.copySignalStateFrom(a));check(c.frames==0);
   float x=.125f,p=0,q=0;check(c.prepareLinear(&x,&q,1));
   // Verify copied signal against a separately prepared source, then consume both.
   check(a.prepareLinear(&x,&p,1));std::array<float,11>up{},clip{};up[0]=clip[0]=x;
   check(a.processPrepared(x,up.data(),clip.data(),1,p)==c.processPrepared(x,up.data(),clip.data(),1,q));
   delayed[pos]=x;pos=(pos+1)%2;
   c.reset();
  }
  check(allocations==before);
 }
 // Malformed configure throws; recover with a complete successful configure.
 SparseEventDecimator invalid;bool threw=false;try{invalid.configure({},1);}catch(const std::invalid_argument&){threw=true;}check(threw);
 invalid.configure({1},1);float y=0;check(invalid.push(.5f,y)&&y==.5f);
 std::cout<<"{\"checks\":"<<checks<<",\"sparse_outputs\":"<<sparseOutputs<<",\"composition_outputs\":"<<compositionOutputs<<",\"processing_allocations\":0,\"passed\":true}\n";
}
