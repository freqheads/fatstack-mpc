#include <dsp_lab/runtime_split_history.hpp>
#include "DynamicsMath.h"
#include <cstring>
#include <iostream>
#include <limits>
#include <cmath>
using H=dsp_lab::runtime::SplitHistory<double,float,float,double,2,128>;
struct Frame {double input[2]{};float legacy[2]{};float knee=.9f;double gain=1;bool active=false,post=false;};
template<class T>bool exact(T a,T b){return std::memcmp(&a,&b,sizeof(T))==0;}
H::Record pack(const Frame&f){return{{f.input[0],f.input[1]},{f.legacy[0],f.legacy[1]},f.knee,f.gain,std::uint8_t(f.active|(f.post<<1))};}
float native(const Frame&f,int c){const double clipped=f.active?fatstackDynamics::softClip(float(f.input[c]),f.knee):f.input[c];const double post=f.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;return float(post*f.gain);}
Frame unpack(const H::Record&r){return{{r.signal[0],r.signal[1]},{r.value[0],r.value[1]},r.control,r.gain,bool(r.flags&1),bool(r.flags&2)};}
int main(){
 H h;std::array<Frame,128> old{};h.reset(pack(Frame{}));
 std::uint64_t checks=0,failures=0,nativeWords=0,firWords=0,negative=0,resets=1,wraps=0;
 auto verify=[&](std::uint64_t t){const auto a=old[t&127];const auto b=unpack(h.load(t));
  for(int c=0;c<2;++c){++checks;failures+=!exact(a.input[c],b.input[c]);++checks;failures+=!exact(a.legacy[c],b.legacy[c]);}
  checks+=4;failures+=!exact(a.knee,b.knee);failures+=!exact(a.gain,b.gain);failures+=a.active!=b.active;failures+=a.post!=b.post;
  if(std::isfinite(a.knee)&&a.knee>0&&std::isfinite(a.gain)&&std::isfinite(a.input[0])&&std::isfinite(a.input[1]))for(int c=0;c<2;++c){++nativeWords;failures+=!exact(native(a,c),native(b,c));
   // FIR output applies fixed postgain unconditionally, regardless of native activity flags.
   const float simulatedFir=float((double(t%97)-48)*.021);const float x=float(fatstackDynamics::multiply(simulatedFir,fatstackMath::decibels(-.1f))*a.gain);const float y=float(fatstackDynamics::multiply(simulatedFir,fatstackMath::decibels(-.1f))*b.gain);++firWords;failures+=!exact(x,y);
   auto bad=b;bad.post=!b.post;negative+=!exact(native(a,c),native(bad,c));
  }
 };
 for(std::uint64_t n=0;n<65549;++n){if(n==0||n==37||n==8191||n==32767){old={};h.reset(pack(Frame{}));++resets;}
  Frame f;f.input[0]=(double(int(n%197)-98))*.03125;f.input[1]=(double(int(n%101)-50))*.0625;f.legacy[0]=float(f.input[0]);f.legacy[1]=float(f.input[1]);f.knee=.2f+float(n%71)*.01f;f.gain=.25+double(n%17)*.125;f.active=n%3;f.post=n%5;
  if(n%173==0){f.input[0]=-0.;f.legacy[1]=-0.f;}if(n%257==0)f.input[1]=std::numeric_limits<double>::denorm_min();
  if(n%509==0)f.knee=std::numeric_limits<float>::quiet_NaN();if(n%997==0)f.gain=std::numeric_limits<double>::infinity();if(n%1297==0)f.input[0]=-std::numeric_limits<double>::infinity();
  old[n&127]=f;h.store(n,pack(f));if(!(n&127))++wraps;
  verify(n);verify(n-16);verify(n-32);verify(n-80);if(n%37==0)for(int k=0;k<128;++k)verify(n-k);
 }
 std::cout<<"{\"checks\":"<<checks<<",\"failures\":"<<failures<<",\"native_words\":"<<nativeWords<<",\"fir_postgain_words\":"<<firWords<<",\"negative_flag_changes_detected\":"<<negative<<",\"resets\":"<<resets<<",\"ring_wraps\":"<<wraps<<",\"baseline_bytes\":"<<sizeof(old)<<",\"split_bytes\":"<<sizeof(h)<<"}\n";
 return failures||negative==0;
}
