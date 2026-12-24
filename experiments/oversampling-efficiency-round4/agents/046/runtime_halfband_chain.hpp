#pragma once
#include "runtime_fir_f32.hpp"
#include <array>
namespace dsp_lab { namespace runtime {
// Explicit caller-owned coefficients; no coefficient design hidden in runtime.
class HalfbandChain {
 std::vector<PolyphaseFirF32<FirF32>> up_;
 std::vector<FirF32> down_;
 std::array<float,8> a_{},b_{};
public:
 void configure(const std::vector<std::vector<float>>& stages) {
  if(stages.empty()||stages.size()>3)throw std::invalid_argument("one to three stages required");
  for(auto& t:stages)if(t.size()<3||!(t.size()&1))throw std::invalid_argument("odd nontrivial taps required");
  up_.resize(stages.size());down_.resize(stages.size());
  unsigned count=1;
  for(std::size_t s=0;s<stages.size();++s){auto taps=stages[s];for(auto& v:taps)v*=2;
   up_[s].configure(taps,2,count);down_[s].configure(stages[s],count*2,2);count*=2;}
 }
 void reset(){for(auto& f:up_)f.reset();for(auto& f:down_)f.reset();}
 bool process(float input,float& output) noexcept {
  if(up_.empty())return false;
  unsigned n=1;a_[0]=input;
  for(auto& f:up_){if(!f.process(a_.data(),b_.data(),n))return false;n*=2;std::copy_n(b_.data(),n,a_.data());}
  for(std::size_t s=down_.size();s-->0;){if(!down_[s].process(a_.data(),b_.data(),n))return false;n/=2;std::copy_n(b_.data(),n,a_.data());}
  output=a_[0];return true;
 }
};
}}
