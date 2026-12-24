#include <dsp_lab/runtime_extrema.hpp>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>
using namespace dsp_lab::runtime;
int main(){
 std::uint64_t checks=0, mismatches=0, decisions=0, stale=0;
 for(int block:{1,37,128,511})for(int scenario=0;scenario<5;++scenario){
  MonotonicExtremum<double,80> hi;
  MonotonicExtremum<float,80,std::less_equal<float>> lo;
  std::vector<double> p(8192); std::vector<float> k(8192);
  std::uint32_t rng=41;
  for(int i=0;i<8192;++i){rng=rng*1664525u+1013904223u;
   p[i]=scenario==0?(i==0?10:0):scenario==1?double(i%89)/89:scenario==2?double(88-i%89)/89:scenario==3?double(rng%10000)/10000:(i%83==0?1:0);
   k[i]=scenario==4?(i%97==0?.1f:.9f):.9f;
  }
  for(int start=0;start<8192;start+=block){
   int end=std::min(8192,start+block), first=std::max(0,start-80);
   hi.expireBefore(first);lo.expireBefore(first);
   double a=0,b=hi.valueOr(0);float c=1,d=lo.valueOr(1);
   for(int i=first;i<start;++i){a=std::max(a,p[i]);c=std::min(c,k[i]);}
   if(a!=b||c!=d)++stale;
   for(int i=start;i<end;++i){a=std::max(a,p[i]);b=std::max(b,p[i]);c=std::min(c,k[i]);d=std::min(d,k[i]);}
   ++checks;if(a!=b||c!=d)++mismatches;
   if((a*1.37<double(c)*.98)!=(b*1.37<double(d)*.98))++decisions;
   for(int i=start;i<end;++i){auto f=std::max(0,i-79);hi.expireBefore(f);lo.expireBefore(f);hi.push(i,p[i]);lo.push(i,k[i]);}
  }
  hi.reset();lo.reset();assert(hi.valueOr(0)==0&&lo.valueOr(1)==1);
 }
 std::cout<<"{\"chunk_certificates\":"<<checks<<",\"extrema_mismatches\":"<<mismatches<<",\"decision_mismatches\":"<<decisions<<",\"stale_history_queries\":"<<stale<<",\"cohorts\":20}"<<std::endl;
 assert(mismatches==0&&decisions==0&&stale==0);
}
