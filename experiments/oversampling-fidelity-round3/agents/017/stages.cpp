#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include <dsp_lab/runtime_tanh_lut.hpp>
extern "C" void stages(const float*x,int n,int f,const float*knees,float*up,float*clipped,float*filtered,float*out){
 using namespace dsp_lab::runtime;
 auto td=fatstackGuardband::taps(f);std::vector<float>d(td.begin(),td.end()),u=d;for(auto&v:u)v*=f;
 PolyphaseFirF32<CmsisFirF32> a;a.configure(u,f,64);CmsisFirF32 b,c;b.configure(d,64*f,f);c.configure(d,64*f);HermiteTanhBlock<512> clip; CubicTanhLut<512,true> lut;
 for(int i=0;i<n;i+=64){int z=std::min(64,n-i);a.process(x+i,up+i*f,z);std::copy(up+i*f,up+(i+z)*f,clipped+i*f);float knee=i>=16?knees[i-16]:.9f;bool constant=true;for(int j=1;j<=z;++j)if((i+j>=16?knees[std::min(n-1,i+j-16)]:.9f)!=knee)constant=false;if(constant)clip.softClip(clipped+i*f,z*f,knee);else for(int j=0;j<z*f;++j){int ix=i+j/f-16;float ka=ix>=0?knees[ix]:.9f,kb=ix+1>=0?knees[ix+1]:.9f;float k=float(double(ka)+(double(kb)-ka)*double(j%f)/f);clipped[i*f+j]=softClipWithTanh(clipped[i*f+j],k,lut);}b.process(clipped+i*f,out+i,z*f);c.process(clipped+i*f,filtered+i*f,z*f);}
}
