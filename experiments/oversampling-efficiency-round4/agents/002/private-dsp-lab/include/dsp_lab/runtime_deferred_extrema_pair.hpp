#pragma once
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <array>
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
namespace dsp_lab::runtime {
// Caller may elide only when its decision is independent of both extrema.
// Finite runs permit bounded ring reconstruction; nonfinite input forces an
// immediate flush and suppresses elision until all nonfinite values expire.
template<class A,class B,std::size_t N> class DeferredExtremaPair {
 static_assert(N>0);
 struct Pair {A maximum;B minimum;};
 std::array<Pair,N> ring{};
 MonotonicWindow<A,N> maxima;
 MonotonicWindow<B,N,std::less_equal<B>> minima;
 std::size_t write=0,used=0,finiteRun=0;
 bool dirty=false;
 public:
 struct Result {bool available;A maximum;B minimum;};
 std::uint64_t elisions=0,rebuilds=0,queuePushes=0;
 void reset(){write=used=finiteRun=0;dirty=false;maxima.reset();minima.reset();elisions=rebuilds=queuePushes=0;}
 Result push(A a,B b,bool independentNegative,bool allInputsFinite){
  finiteRun=allInputsFinite?std::min(N,finiteRun+1):0;
  if(independentNegative&&finiteRun>=N){
   ring[write]={a,b};write=(write+1)%N;used=std::min(N,used+1);
   dirty=true;++elisions;return {false,A{},B{}};
  }
  if(dirty){
   maxima.reset();minima.reset();
   const auto count=std::min(used,N-1),first=(write+N-count)%N;
   for(std::size_t n=0;n<count;++n){auto p=ring[(first+n)%N];maxima.push(p.maximum);minima.push(p.minimum);++queuePushes;}
   dirty=false;++rebuilds;
  }
  auto high=maxima.push(a);auto low=minima.push(b);++queuePushes;
  ring[write]={a,b};write=(write+1)%N;used=std::min(N,used+1);
  return {true,high,low};
 }
};
}
