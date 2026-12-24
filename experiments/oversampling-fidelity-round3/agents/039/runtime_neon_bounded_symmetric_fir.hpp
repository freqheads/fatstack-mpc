#pragma once
#include <dsp_lab/runtime_fir_f32.hpp>
#include <cmath>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
namespace dsp_lab { namespace runtime {
// Experimental regrouping. Ordered newest-first fallback; no CMSIS bit parity.
class NeonBoundedSymmetricFirF32 {
 std::vector<float> b_,s_; std::size_t maximum_=0; unsigned stride_=1;
 float bound_=1.00001f; bool eligible_=false; bool historyCertified_=true; std::size_t fast_=0,slow_=0;
public:
 void configure(const std::vector<float>& b,std::size_t maximum,unsigned stride=1,float bound=1.00001f){
  auto extent=fir32_detail::stateSize(b.size(),maximum,stride);
  if(!std::isfinite(bound)||bound<=0)throw std::invalid_argument("invalid signal bound");
  b_=b;s_.assign(extent,0);maximum_=maximum;stride_=stride;bound_=bound;
  eligible_=double(bound)*2<=std::numeric_limits<float>::max();double l1=0;
  for(std::size_t i=0;i<b.size();++i){eligible_=eligible_&&std::isfinite(b[i])&&std::memcmp(&b[i],&b[b.size()-1-i],sizeof(float))==0; l1+=std::abs(double(b[i]));}
  // Conservative factor two leaves ample room for pair multiplication and accumulation rounding.
  eligible_=eligible_&&l1*double(bound)*2<=std::numeric_limits<float>::max();fast_=slow_=0;historyCertified_=true;
 }
 void reserve(std::size_t maximum){if(maximum<=maximum_)return;auto n=fir32_detail::stateSize(b_.size(),maximum,stride_);s_.resize(n,0);maximum_=maximum;}
 void reset()noexcept{std::fill(s_.begin(),s_.end(),0);fast_=slow_=0;historyCertified_=true;}
 bool copySignalStateFrom(const NeonBoundedSymmetricFirF32& o)noexcept{
  if(b_.empty()||maximum_!=o.maximum_||stride_!=o.stride_||bound_!=o.bound_||b_.size()!=o.b_.size()||s_.size()!=o.s_.size()||std::memcmp(b_.data(),o.b_.data(),b_.size()*sizeof(float)))return false;
  std::copy(o.s_.begin(),o.s_.end(),s_.begin());historyCertified_=o.historyCertified_;return true;
 }
 std::size_t storageBytes()const noexcept{return (b_.capacity()+s_.capacity())*sizeof(float);}
 std::size_t fastBlocks()const noexcept{return fast_;} std::size_t fallbackBlocks()const noexcept{return slow_;}
 bool historyIsCertifiedBounded()const noexcept{return historyCertified_;}
 // Precondition: every current input is finite and abs(input)<=configured bound.
 // A false history certificate triggers the checked route; caller cannot assert history.
 bool processAssumingBounded(const float* in,float* out,std::size_t count)noexcept{
  return processImpl(in,out,count,historyCertified_);
 }
 bool process(const float* in,float* out,std::size_t count)noexcept{return processImpl(in,out,count,false);}
private:
 bool processImpl(const float* in,float* out,std::size_t count,bool certified)noexcept{
  if(b_.empty()||count>maximum_||count%stride_)return false;if(!count)return true;if(!in||!out)return false;
  auto h=b_.size()-1;std::copy_n(in,count,s_.data()+h);bool safe=eligible_;
  // Include CURRENT history and complete incoming block, even non-output tail samples.
  for(std::size_t i=0;!certified&&safe&&i<h+count;++i)safe=std::isfinite(s_[i])&&std::abs(s_[i])<=bound_;
  if(safe)++fast_;else ++slow_;
  for(std::size_t n=0;n<count/stride_;++n){auto p=s_.data()+h+n*stride_;float y=0;
   if(safe){std::size_t k=0;
#if defined(__ARM_NEON)
    float32x4_t acc=vdupq_n_f32(0);
    for(;k+4<=b_.size()/2;k+=4){
      auto near=vld1q_f32(p-std::ptrdiff_t(k)-3);
      near=vrev64q_f32(near); near=vextq_f32(near,near,2);
      auto far=vld1q_f32(p-std::ptrdiff_t(b_.size()-1-k));
      auto pair=vaddq_f32(near,far);
      acc=vaddq_f32(acc,vmulq_f32(pair,vld1q_f32(b_.data()+k)));
    }
    // Four independent nonfused lanes; explicitly ordered horizontal reduction.
    y=((vgetq_lane_f32(acc,0)+vgetq_lane_f32(acc,1))+vgetq_lane_f32(acc,2))+vgetq_lane_f32(acc,3);
#endif
    for(;k<b_.size()/2;++k)y+=(p[-std::ptrdiff_t(k)]+p[-std::ptrdiff_t(b_.size()-1-k)])*b_[k];if(b_.size()%2)y+=p[-std::ptrdiff_t(k)]*b_[k];}
   else for(std::size_t k=0;k<b_.size();++k)y+=p[-std::ptrdiff_t(k)]*b_[k];out[n]=y;
  }
  std::memmove(s_.data(),s_.data()+count,h*sizeof(float));
  historyCertified_=certified||safe;
  if(!historyCertified_){historyCertified_=true;for(std::size_t i=0;i<h;++i)if(!std::isfinite(s_[i])||std::abs(s_[i])>bound_){historyCertified_=false;break;}}
  return true;
 }
};
}}
