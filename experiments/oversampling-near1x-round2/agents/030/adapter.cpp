#include <dsp_lab/allpass_halfband.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <array>
#include <vector>
#include <cassert>
#include <cmath>
using B=dsp_lab::runtime::HalfbandAllpassF32<3>;
B make(){B h;h.even.a={.036681502163648f,.274631759379454f,.561098969787919f};h.odd.a={.136547624631957f,.423138617436566f,.677540049974162f};return h;}
extern "C" void render(const float*x,float*y,int n,int factor,int pad,float knee){B u1=make(),u2=make(),d1=make(),d2=make();std::vector<float> delay(pad,0);int pos=0;for(int k=0;k<n;++k){float a[2],b[4],c[2];u1.interpolate(x[k],a);float v;if(factor==4){u2.interpolate(a[0],b);u2.interpolate(a[1],b+2);for(auto&t:b)t=dsp_lab::runtime::softClip(t,knee);c[0]=d2.decimate(b);c[1]=d2.decimate(b+2);v=d1.decimate(c);}else{for(auto&t:a)t=dsp_lab::runtime::softClip(t,knee);v=d1.decimate(a);}if(pad){y[k]=delay[pos];delay[pos]=v;pos=(pos+1)%pad;}else y[k]=v;}}
extern "C" void base(const float*x,float*y,int n,float knee){for(int k=0;k<n;++k)y[k]=dsp_lab::runtime::softClip(x[k],knee);}
#ifdef CONTRACT
int main(){for(int k=0;k<20;++k){auto a=make(),b=make();float x[2],y[2];for(int i=0;i<4096;++i){float v=std::sin(float(i*.17));a.interpolate(v,x);b.interpolate(v,y);assert(x[0]==y[0]&&x[1]==y[1]);assert(std::isfinite(x[0])&&std::isfinite(x[1]));}a.reset();b=make();for(int i=0;i<128;++i){a.interpolate(.1f,x);b.interpolate(.1f,y);assert(x[0]==y[0]&&x[1]==y[1]);}}}
#endif
