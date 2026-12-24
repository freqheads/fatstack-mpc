#pragma once
#include <vector>
#include <algorithm>
#include <cstdint>
#include <stdexcept>
namespace dsp_lab { namespace runtime {
// Event scatter: an exactly zero input performs no coefficient MACs.
class SparseEventDecimator {
 std::vector<float> b_,pending_; unsigned f_=1; std::uint64_t t_=0,macs_=0,events_=0;
public:
 void configure(const std::vector<float>& b,unsigned factor) {
  if(b.empty()||!factor)throw std::invalid_argument("empty FIR or zero factor");
  b_=b;f_=factor;pending_.assign((b.size()+factor-1)/factor+1,0);reset();
 }
 void reset(){std::fill(pending_.begin(),pending_.end(),0);t_=macs_=events_=0;}
 // No allocations. Caller supplies finite, bounded residuals. No implicit threshold.
 bool push(float residual,float& output){
  if(residual!=0){++events_;unsigned phase=unsigned((f_-t_%f_)%f_);
   for(std::size_t k=phase;k<b_.size();k+=f_){
    pending_[((t_+k)/f_)%pending_.size()]+=residual*b_[k];++macs_;
   }
  }
  bool emits=t_%f_==0;
  if(emits){auto j=(t_/f_)%pending_.size();output=pending_[j];pending_[j]=0;}
  ++t_;return emits;
 }
 std::uint64_t macs()const{return macs_;} std::uint64_t events()const{return events_;}
};
}}
