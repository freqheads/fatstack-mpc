#pragma once
#include "runtime_sparse_event_decimator.hpp"
#include <cmath>
namespace dsp_lab { namespace runtime {
// Caller supplies same-factor interpolated and clipped samples, phase zero first.
class BoundedSparseComposition {
 std::vector<float>d_,g_,base_,history_;SparseEventDecimator events_;unsigned f_=1;
 static void push(std::vector<float>&v,float x){for(size_t j=v.size()-1;j;--j)v[j]=v[j-1];v[0]=x;}
 static float dot(const std::vector<float>&a,const std::vector<float>&b){float y=0;for(size_t j=0;j<a.size();++j)y+=a[j]*b[j];return y;}
public:
 uint64_t baseMAC=0,directMAC=0,fallback=0,frames=0;
 void configure(const std::vector<float>&d,const std::vector<float>&g,unsigned f){if(d.empty()||g.empty()||!f)throw std::invalid_argument("dimensions");d_=d;g_=g;f_=f;base_.resize(g.size());history_.resize(d.size());events_.configure(d,f);reset();}
 void reset(){std::fill(base_.begin(),base_.end(),0);std::fill(history_.begin(),history_.end(),0);events_.reset();baseMAC=directMAC=fallback=frames=0;}
 // Default copy includes every history, pending event, phase and counter; same configuration only.
 float process(float x,const float*up,const float*clipped,float maximum){
  push(base_,x);bool safe=f_!=2;for(float v:base_)safe=safe&&std::isfinite(v)&&std::abs(v)<=maximum;
  float linear=0;if(safe){linear=dot(base_,g_);baseMAC+=g_.size();}else ++fallback;
  float y=0;for(unsigned p=0;p<f_;++p){push(history_,clipped[p]);float correction=0;bool emit=events_.push(safe?clipped[p]-up[p]:0,correction);if(emit){if(safe)y=linear+correction;else {y=dot(history_,d_);directMAC+=d_.size();}}}++frames;return y;
 }
 uint64_t eventMAC()const{return events_.macs();}uint64_t eventCount()const{return events_.events();}
};
}}
