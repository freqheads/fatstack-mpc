#pragma once
#include <array>
#include <cstddef>
#include <cstring>
namespace dsp_lab { namespace runtime {
// An exact input-keyed cache; no approximation, phase reassociation or allocation.
class PhaseRampCache {
 std::array<float,65> keys_{};
 std::array<float,512> values_{};
 unsigned factor_=0,count_=0; bool valid_=false;
public:
 struct Result {const float* values; bool hit;};
 void invalidate() noexcept {valid_=false;}
 Result materialize(const float* endpoints,unsigned count,unsigned factor) noexcept {
  if(!endpoints||!count||count>64||(factor!=2&&factor!=4&&factor!=8))return {nullptr,false};
  const auto bytes=std::size_t(count+1)*sizeof(float);
  if(valid_&&factor_==factor&&count_==count&&std::memcmp(keys_.data(),endpoints,bytes)==0)return {values_.data(),true};
  for(unsigned n=0;n<count;++n)for(unsigned phase=0;phase<factor;++phase)
   values_[n*factor+phase]=float(double(endpoints[n])+(double(endpoints[n+1])-endpoints[n])*double(phase)/factor);
  std::memcpy(keys_.data(),endpoints,bytes);factor_=factor;count_=count;valid_=true;
  return {values_.data(),false};
 }
};
}}
