#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <algorithm>
#include <vector>
extern "C" void render(const float*x,float*y,int n,int f,const double*c,int taps,int pad,int chunk){
 std::vector<double>d(c,c+taps),u=d;for(auto&v:u)v*=f;
 dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up;
 dsp_lab::runtime::FirF64 down;up.configure(u,f,chunk);down.configure(d,chunk*f,f);
 std::vector<double> in(chunk),hi(chunk*f),lo(chunk);std::vector<float> raw(n);
 for(int s=0;s<n;s+=chunk){int z=std::min(chunk,n-s);for(int i=0;i<z;++i)in[i]=x[s+i];up.process(in.data(),hi.data(),z);for(int i=0;i<z*f;++i)hi[i]=dsp_lab::runtime::softClip(float(hi[i]),.7f);down.process(hi.data(),lo.data(),z*f);for(int i=0;i<z;++i)raw[s+i]=float(lo[i]);}
 for(int i=0;i<n;++i)y[i]=i>=pad?raw[i-pad]:0;
}
extern "C" void base(const float*x,float*y,int n){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(x[i],.7f);}
