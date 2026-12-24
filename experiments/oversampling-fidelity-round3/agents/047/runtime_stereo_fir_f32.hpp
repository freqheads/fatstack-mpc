#pragma once
#include "runtime_fir_f32.hpp"
namespace dsp_lab { namespace runtime {
// Scalar newest-first arithmetic; compiler contraction remains caller policy.
// Independent histories, no mono shortcut. Nonoverlapping output channels required.
class StereoFirF32 {
 std::vector<float> c_, l_, r_; std::size_t max_=0; unsigned stride_=1;
public:
 void configure(const std::vector<float>& c,std::size_t m,unsigned s=1) {
  auto z=fir32_detail::stateSize(c.size(),m,s); c_=c;l_.assign(z,0.f);r_.assign(z,0.f);max_=m;stride_=s;
 }
 void reset() noexcept {std::fill(l_.begin(),l_.end(),0.f);std::fill(r_.begin(),r_.end(),0.f);}
 bool process(const float* l,const float* r,float* ol,float* or_,std::size_t n) noexcept {
  if(c_.empty()||n>max_||n%stride_)return false;
  if(!n)return true;
  if(!l||!r||!ol||!or_||ol==or_)return false;
  auto h=c_.size()-1;std::copy_n(l,n,l_.data()+h);std::copy_n(r,n,r_.data()+h);
  auto outputs=n/stride_;std::size_t i=0;
  for(;i+3<outputs;i+=4) {
   float a[4]={},b[4]={};
   for(std::size_t k=0;k<c_.size();++k) {
    const float coefficient=c_[k];
    for(unsigned j=0;j<4;++j) {auto p=h+(i+j)*stride_-k;a[j]+=l_[p]*coefficient;b[j]+=r_[p]*coefficient;}
   }
   for(unsigned j=0;j<4;++j){ol[i+j]=a[j];or_[i+j]=b[j];}
  }
  for(;i<outputs;++i){float a=0,b=0;for(std::size_t k=0;k<c_.size();++k){float v=c_[k];auto p=h+i*stride_-k;a+=l_[p]*v;b+=r_[p]*v;}ol[i]=a;or_[i]=b;}
  std::memmove(l_.data(),l_.data()+n,h*sizeof(float));std::memmove(r_.data(),r_.data()+n,h*sizeof(float));return true;
 }
};
}}
