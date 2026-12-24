#include <dsp_lab/runtime_deferred_extrema_pair.hpp>
#include <iostream>
#include <limits>
#include <cstdint>
#include <cstring>
int main(){
 using namespace dsp_lab::runtime;
 std::uint64_t mismatches=0,frames=0,elisions=0,rebuilds=0,pushes=0,negative=0;
 for(int scenario=0;scenario<12;++scenario){
  MonotonicWindow<double,81> highs;MonotonicWindow<float,81,std::less_equal<float>> lows;
  DeferredExtremaPair<double,float,81> lazy;std::uint32_t rng=0x59192+scenario;
  for(int n=0;n<18000;++n){rng=rng*1664525u+1013904223u;
   double l=(int(rng>>16)-32768)/8192.;double r=-l*.43;
   float k=.9f;int phase=n%3000;
   if(phase<1000){l*=.0001;r*=.0001;}
   if(scenario==1)r=0;if(scenario==2)l=0;
   if(scenario==3)k=(n%91==0)?.01f:.9f;
   if(scenario==4)k=-.1f;
   if(scenario==5&&phase==1500)l=std::numeric_limits<double>::quiet_NaN();
   if(scenario==6&&phase==1500)r=std::numeric_limits<double>::quiet_NaN();
   if(scenario==7&&phase==1500)k=std::numeric_limits<float>::quiet_NaN();
   if(scenario==8&&phase==1500)l=std::numeric_limits<double>::infinity();
   if(scenario==9&&phase==1500)k=-std::numeric_limits<float>::infinity();
   if(scenario==10){l=(n%2)?0.:-0.;r=-l;}
   if(scenario==11)k=(phase<2000)?.9f:1.4f;
   const double local=std::max(std::abs(l),std::abs(r));bool finite=std::isfinite(l)&&std::isfinite(r)&&std::isfinite(k);
   double peak=highs.push(local);float knee=std::min(1.f,lows.push(k));
   bool expected=finite&&peak*1.3125<double(knee)*.98;
   bool witness=finite&&!(local*1.3125<double(std::min(1.f,k))*.98);
   auto v=lazy.push(local,k,witness,finite);
   bool actual=v.available?(finite&&v.maximum*1.3125<double(std::min(1.f,v.minimum))*.98):false;
   mismatches+=expected!=actual;negative+=witness;++frames;
  }
  elisions+=lazy.elisions;rebuilds+=lazy.rebuilds;pushes+=lazy.queuePushes;
 }
 std::cout<<"{\"frames\":"<<frames<<",\"mismatches\":"<<mismatches<<",\"elisions\":"<<elisions<<",\"rebuilds\":"<<rebuilds<<",\"queue_pair_pushes\":"<<pushes<<",\"negative_witnesses\":"<<negative<<"}\n";
 return mismatches?1:0;
}
