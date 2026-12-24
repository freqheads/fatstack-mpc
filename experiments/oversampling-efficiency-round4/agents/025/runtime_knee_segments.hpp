#pragma once
#include <cstddef>
#include <cmath>
namespace dsp_lab { namespace runtime {
// A local run iterator. Getter(index) must expose count+1 stable float values.
template<class Getter> class KneeSegments {
 Getter get_;std::size_t count_,cursor_=0;
 static bool constant(float a,float b){return a>0.f && std::isfinite(a) && a==b;}
public:
 struct Segment {std::size_t begin,end;bool constant;float value;};
 KneeSegments(Getter get,std::size_t count):get_(get),count_(count){}
 bool next(Segment& s){
  if(cursor_==count_)return false;
  s.begin=cursor_;const float a=get_(cursor_),b=get_(cursor_+1);
  s.constant=constant(a,b);s.value=a;++cursor_;
  while(cursor_<count_){const float x=get_(cursor_),y=get_(cursor_+1);
   if(constant(x,y)!=s.constant || (s.constant && x!=s.value))break;
   ++cursor_;
  }
  s.end=cursor_;return true;
 }
};
// Caller owns count*factor output words. factor must be nonzero; count+1 source.
template<class Getter> std::size_t renderKneeSegments(Getter get,std::size_t count,unsigned factor,float* output,std::size_t* constants=nullptr){
 KneeSegments<Getter> it(get,count);typename KneeSegments<Getter>::Segment s;std::size_t segments=0;
 while(it.next(s)){++segments;
  if(s.constant){for(auto n=s.begin;n<s.end;++n)for(unsigned phase=0;phase<factor;++phase)output[n*factor+phase]=s.value;if(constants)*constants+=s.end-s.begin;}
  else for(auto n=s.begin;n<s.end;++n){const float a=get(n),b=get(n+1);
   for(unsigned phase=0;phase<factor;++phase)output[n*factor+phase]=float(double(a)+(double(b)-a)*double(phase)/factor);
  }
 }
 return segments;
}
}}
