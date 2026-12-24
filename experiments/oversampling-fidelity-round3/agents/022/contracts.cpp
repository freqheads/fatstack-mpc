#include <dsp_lab/runtime_monotonic_window.hpp>
#include <array>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
int main(){
 dsp_lab::runtime::MonotonicWindow<double,81> hi;
 dsp_lab::runtime::MonotonicWindow<float,81,std::less_equal<float>> lo;
 std::array<double,81> p{};std::array<float,81> k{};unsigned seed=7;unsigned safe=0,oracleSafe=0;unsigned checks=0;
 for(unsigned i=0;i<100000;++i){
  if(i%1733==0){hi.reset();lo.reset();safe=oracleSafe=0;}
  unsigned age=i%1733;seed=1664525*seed+1013904223;
  double value=age%19?double(seed%1024)/1024.:0.;float knee=.8f+float(seed%17)*.01f;
  p[age%81]=value;k[age%81]=knee;
  double max=0;float min=1;
  for(unsigned n=0;n<std::min(age+1,81u);++n){max=std::max(max,p[(age-n)%81]);min=std::min(min,k[(age-n)%81]);}
  auto a=hi.push(value);auto b=lo.push(knee);assert(a==max);assert(b==min);
  safe=a*1.01<b*.98?safe+1:0;oracleSafe=max*1.01<min*.98?oracleSafe+1:0;assert(safe==oracleSafe);checks+=3;
 }
 std::printf("{\"frames\":100000,\"exact_window_and_decision_checks\":%u,\"resets\":58,\"passed\":true}\n",checks);
}
