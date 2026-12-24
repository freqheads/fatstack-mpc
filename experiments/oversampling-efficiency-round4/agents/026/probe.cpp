#include <dsp_lab/runtime_revision_value_cache.hpp>
#include "DynamicsMath.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <iostream>
#include <limits>
using Cache=dsp_lab::runtime::RevisionValueCache<float,128>;
std::uint32_t bits(float x){std::uint32_t u;std::memcpy(&u,&x,4);return u;}
float word(std::uint32_t u){float x;std::memcpy(&x,&u,4);return x;}
struct Frame{double x[2]{};float knee=.9f;double gain=1;bool active=false,post=false;};
float actual(const Frame& f,int c){const double clipped=f.active?fatstackDynamics::softClip(float(f.x[c]),f.knee):f.x[c];const double post=f.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;return float(post*f.gain);}
float regrouped(const Frame& f,int c){const double clipped=f.active?fatstackDynamics::softClip(float(f.x[c]),f.knee):f.x[c];return f.post?float(clipped*(double(fatstackMath::decibels(-.1f))*f.gain)):float(clipped*f.gain);}
int main(){
 std::array<Frame,128> history{};std::array<Cache,2> caches,unsafe;std::uint64_t exact=0,failures=0,staleNegative=0,currentGainNegative=0,regroupNegative=0,resets=0,computes=0,revisionChecks=0,nonfinite=0;
 for(std::uint64_t i=0;i<131072;++i){
  if(i%8191==0){for(auto& c:caches)c.reset();for(auto& c:unsafe)c.reset();history={};++resets;}
  Frame f;f.x[0]=double(int((i*7919)%65521)-32760)/13017.;f.x[1]=double(int((i*1543)%65519)-32750)/17011.;f.knee=.4f+float(i%31)*.015f;f.gain=double(float(.03+double(i%97)*.0317));f.active=i%7!=0;f.post=i%5!=0;
  if(i%41==0){f.x[0]=-0.;f.x[1]=0.;}if(i%43==0)f.x[0]=word(1);if(i%47==0)f.gain=-0.;
  if(i%101==0)f.gain=std::numeric_limits<double>::infinity();if(i%103==0)f.gain=std::numeric_limits<double>::quiet_NaN();
  history[i&127]=f;const auto key=i-32;const auto& delayed=history[key&127];
  for(int c=0;c<2;++c){
   const auto expected=actual(delayed,c);if(!std::isfinite(expected))++nonfinite;
   const auto got=caches[c].getOrCompute(key,0,[&]{++computes;return actual(delayed,c);});
   ++exact;if(bits(got)!=bits(expected))++failures;
   const auto twice=caches[c].getOrCompute(key,0,[&]{++computes;return actual(delayed,c);});++exact;if(bits(twice)!=bits(expected))++failures;
   Frame changed=delayed;changed.gain=std::isfinite(delayed.gain)?delayed.gain+1.03125:1.03125;
   unsafe[c].getOrCompute(key,0,[&]{return actual(delayed,c);});const float stale=unsafe[c].getOrCompute(key,0,[&]{return actual(changed,c);});if(bits(stale)!=bits(actual(changed,c)))++staleNegative;
   const float revised=caches[c].getOrCompute(key,1,[&]{return actual(changed,c);});++revisionChecks;if(bits(revised)!=bits(actual(changed,c)))++failures;
   Frame wrong=delayed;wrong.gain=f.gain;if(bits(actual(wrong,c))!=bits(expected))++currentGainNegative;
   if(bits(regrouped(delayed,c))!=bits(expected))++regroupNegative;
  }
 }
 const auto ok=failures==0&&staleNegative>0&&currentGainNegative>0&&regroupNegative>0;
 std::string s="{\"exact_words\":"+std::to_string(exact)+",\"revision_checks\":"+std::to_string(revisionChecks)+",\"failures\":"+std::to_string(failures)+",\"stale_gain_negative\":"+std::to_string(staleNegative)+",\"current_gain_negative\":"+std::to_string(currentGainNegative)+",\"regroup_negative\":"+std::to_string(regroupNegative)+",\"nonfinite_words\":"+std::to_string(nonfinite)+",\"resets\":"+std::to_string(resets)+",\"computes\":"+std::to_string(computes)+"}";
 std::cout<<s<<'\n';std::cerr<<s<<'\n';return ok?0:1;
}
