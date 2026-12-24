#pragma once
#include "runtime_sparse_event_decimator.hpp"
#include <cmath>
namespace dsp_lab { namespace runtime {
class BoundedSparseComposition {
 std::vector<float>d_,g_,base_,history_;SparseEventDecimator events_;unsigned f_=1,uSupport_=1,drain_=0,dHorizon_=0;
 static void push(std::vector<float>&v,float x){for(size_t j=v.size()-1;j;--j)v[j]=v[j-1];v[0]=x;}
 static float dot(const std::vector<float>&a,const std::vector<float>&b){float y=0;for(size_t j=0;j<a.size();++j)y+=a[j]*b[j];return y;}
public:
 uint64_t baseMAC=0,directMAC=0,fallback=0,frames=0,admittedFallback=0,omitted=0,drainFrames=0;
 void configure(const std::vector<float>&d,const std::vector<float>&g,unsigned f,unsigned interpolationSupport){if(d.empty()||g.empty()||!f||!interpolationSupport||interpolationSupport>g.size())throw std::invalid_argument("dimensions");d_=d;g_=g;f_=f;uSupport_=interpolationSupport;dHorizon_=unsigned((d.size()+f-1)/f);base_.resize(g.size());history_.resize(d.size());events_.configure(d,f);reset();}
 void reset(){std::fill(base_.begin(),base_.end(),0);std::fill(history_.begin(),history_.end(),0);events_.reset();baseMAC=directMAC=fallback=frames=admittedFallback=omitted=drainFrames=drain_=0;}
 float process(float x,const float*up,const float*clipped,float maximum){
  push(base_,x);bool baseSafe=f_!=2,uSafe=true;for(size_t j=0;j<base_.size();++j){bool ok=std::isfinite(base_[j])&&std::abs(base_[j])<=maximum;baseSafe=baseSafe&&ok;if(j<uSupport_)uSafe=uSafe&&ok;}
  // The residual queue must never receive nonfinite/unsafe input. Missing events
  // force direct output until their entire high-rate D support has expired.
  bool admit=uSafe;for(unsigned p=0;p<f_;++p)admit=admit&&std::isfinite(up[p])&&std::isfinite(clipped[p])&&std::isfinite(clipped[p]-up[p]);
  if(!admit)drain_=dHorizon_;else if(drain_)--drain_;
  bool safe=baseSafe&&drain_==0;if(drain_)++drainFrames;
  float linear=0;if(safe){linear=dot(base_,g_);baseMAC+=g_.size();}else ++fallback;
  float y=0;for(unsigned p=0;p<f_;++p){push(history_,clipped[p]);float correction=0;float residual=admit?clipped[p]-up[p]:0;if(!admit)++omitted;else if(!safe&&residual!=0)++admittedFallback;bool emit=events_.push(residual,correction);if(emit){if(safe)y=linear+correction;else {y=dot(history_,d_);directMAC+=d_.size();}}}++frames;return y;
 }
 uint64_t eventMAC()const{return events_.macs();}uint64_t eventCount()const{return events_.events();}
};
}}
