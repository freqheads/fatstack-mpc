#include <dsp_lab/runtime_delay.hpp>
#include "DynamicsMath.h"
#include "FastApproxMath.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
struct Frame { double input[2]{}; float knee=.9f; double gain=1; bool active=false,post=false; };
static float original(const Frame& f,int c){
 const double clipped=f.active?fatstackDynamics::softClip(float(f.input[c]),f.knee):f.input[c];
 const double post=f.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;
 return float(post*f.gain);
}
struct NativeDelay {
 std::array<std::array<float,32>,2> ring{}; unsigned cursor=0;
 void reset(){ring={};cursor=0;}
 std::array<float,2> push(const std::array<float,2>& completed){
  std::array<float,2> out;
  for(int c=0;c<2;++c)out[c]=dsp_lab::runtime::exchangeDelay(ring[c],cursor,completed[c]);
  cursor=(cursor+1)&31;return out;
 }
};
int main(){
 uint64_t words=0,mismatch=0,doubleGain=0,doublePost=0,currentGain=0,nonfiniteWords=0,resets=0;
 for(int special=0;special<2;++special)for(int block:{1,37,128,511}){
  NativeDelay delay;std::array<Frame,128> history{};uint64_t cursor=0;
  for(int base=0;base<8197;base+=block)for(int j=0;j<block&&base+j<8197;++j){
   int n=base+j;if(n==0||n==31||n==4097){delay.reset();history={};cursor=0;++resets;}
   Frame f;f.knee=.07f+float(n%251)/300.f;f.gain=(n%19==0?0.0:(n%23==0?-1.0:0.03125+double(n%97)/17));f.active=n%7!=0;f.post=n%11!=0;
   for(int c=0;c<2;++c){f.input[c]=double(((n*(c?71:47))%2001)-1000)/127.;if(n<40||n>7000)f.input[c]=0.;if(n%31==0)f.input[c]=-0.;if(n%37==0)f.input[c]=double(std::numeric_limits<float>::denorm_min());
    if(special&&n%101==0)f.input[c]=std::numeric_limits<double>::infinity();if(special&&n%103==0)f.input[c]=std::numeric_limits<double>::quiet_NaN();}
   history[cursor&127]=f;
   const auto& past=history[(cursor-32)&127];
   std::array<float,2> real{original(f,0),original(f,1)};auto transported=delay.push(real);
   for(int c=0;c<2;++c){float expected=original(past,c),actual=transported[c];++words;if(!std::isfinite(expected))++nonfiniteWords;
    mismatch+=std::memcmp(&expected,&actual,4)!=0;
    float wrongGain=float(double(actual)*past.gain);doubleGain+=std::memcmp(&expected,&wrongGain,4)!=0;
    float wrongPost=fatstackDynamics::multiply(actual,fatstackMath::decibels(-.1f));doublePost+=std::memcmp(&expected,&wrongPost,4)!=0;
    Frame without=past;without.gain=1;float wrongCurrent=float(double(original(without,c))*f.gain);currentGain+=std::memcmp(&expected,&wrongCurrent,4)!=0;
   }++cursor;
  }
 }
 std::cout<<"{\"words\":"<<words<<",\"mismatches\":"<<mismatch<<",\"double_gain_negative_mismatches\":"<<doubleGain<<",\"double_post_negative_mismatches\":"<<doublePost<<",\"current_gain_negative_mismatches\":"<<currentGain<<",\"nonfinite_words\":"<<nonfiniteWords<<",\"resets\":"<<resets<<"}\n";
 return mismatch?1:0;
}
