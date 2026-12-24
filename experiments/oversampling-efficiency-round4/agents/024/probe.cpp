#include <dsp_lab/runtime_phase_ramp_cache.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
using dsp_lab::runtime::PhaseRampCache;
static float word(std::uint32_t u){float x;std::memcpy(&x,&u,4);return x;}
static bool eq(float a,float b){return std::memcmp(&a,&b,4)==0;}
int main(){
 PhaseRampCache cache;
 std::uint64_t failures=0,words=0,hits=0,misses=0,negative=0,invalid=0,resets=0;
 const unsigned counts[]={1,37,64},factors[]={2,4,8};
 std::array<float,65> knees{},copy{};std::array<float,512> prior{};
 for(unsigned trial=0;trial<3600;++trial){
  unsigned count=counts[trial%3],factor=factors[(trial/3)%3];
  for(unsigned n=0;n<=count;++n){
   knees[n]=float(.2+double((trial*17+n*13)%997)/1000.);
   if(trial%17==0)knees[n]=word(n%2?0x80000000u:0u);
   if(trial%31==0&&n==count/2)knees[n]=word(0x7fc00031u+(trial%13));
   if(trial%43==0&&n==count/3)knees[n]=std::numeric_limits<float>::infinity();
   if(trial%47==0&&n==count/4)knees[n]=word(1u);
  }
  if(trial%97==0){cache.invalidate();++resets;}
  auto a=cache.materialize(knees.data(),count,factor);a.hit?++hits:++misses;
  for(unsigned n=0;n<count;++n)for(unsigned p=0;p<factor;++p){
   const float ref=float(double(knees[n])+(double(knees[n+1])-knees[n])*double(p)/factor);
   ++words;if(!eq(a.values[n*factor+p],ref))++failures;
   prior[n*factor+p]=a.values[n*factor+p];
  }
  copy=knees;auto b=cache.materialize(copy.data(),count,factor);b.hit?++hits:++misses;if(!b.hit)++failures;
  for(unsigned i=0;i<count*factor;++i){++words;if(!eq(b.values[i],prior[i]))++failures;}
  // Changing only last endpoint must miss; a cache omitting it gives stale output.
  knees[count]=float(.123+trial*.00001);auto c=cache.materialize(knees.data(),count,factor);c.hit?++hits:++misses;
  if(c.hit && !eq(knees[count],copy[count]))++failures;
  for(unsigned n=0;n<count;++n)for(unsigned p=0;p<factor;++p){
   const float ref=float(double(knees[n])+(double(knees[n+1])-knees[n])*double(p)/factor);
   ++words;if(!eq(c.values[n*factor+p],ref))++failures;
   if(!eq(prior[n*factor+p],ref))++negative;
  }
  for(unsigned bad: {0u,65u}){if(cache.materialize(knees.data(),bad,factor).values)++failures;else ++invalid;}
  if(cache.materialize(nullptr,count,factor).values)++failures;else ++invalid;
  if(cache.materialize(knees.data(),count,3).values)++failures;else ++invalid;
  auto d=cache.materialize(knees.data(),count,factor);if(!d.hit)++failures;else ++hits;
 }
 // Same numeric zero must not hide a changed sign bit in the endpoint key.
 std::array<float,2> z{0.f,0.f};cache.invalidate();cache.materialize(z.data(),1,2);z[1]=word(0x80000000u);
 if(cache.materialize(z.data(),1,2).hit)++failures;
 std::string s="{\"calls\":3600,\"words\":"+std::to_string(words)+",\"failures\":"+std::to_string(failures)+",\"hits\":"+std::to_string(hits)+",\"misses\":"+std::to_string(misses)+",\"stale_last_endpoint_negative\":"+std::to_string(negative)+",\"invalid_rejections\":"+std::to_string(invalid)+",\"resets\":"+std::to_string(resets)+"}";
 std::cout<<s<<'\n';std::cerr<<s<<'\n';return failures||!negative?1:0;
}
