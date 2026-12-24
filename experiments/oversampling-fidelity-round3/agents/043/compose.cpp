#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include <dsp_lab/runtime_bounded_sparse_composition.hpp>
#include "GuardbandCoefficients.h"
extern "C" void compose(const float*x,int n,int f,const float*knees,float*out,unsigned long long*counts){
 using namespace dsp_lab::runtime;auto td=fatstackGuardband::taps(f);std::vector<float>d(td.begin(),td.end()),u=d,g(65);for(auto&v:u)v*=f;
 for(int n=0;n<65;++n){double v=0;for(int k=0;k<int(u.size());++k){int j=n*f-k;if(j>=0&&j<int(d.size()))v+=double(u[k])*d[j];}g[n]=float(v);}
 PolyphaseFirF32<CmsisFirF32>a;a.configure(u,f,64);BoundedSparseComposition b;b.configure(d,g,f,unsigned((u.size()+f-1)/f));CmsisFirF32 direct;if(f==2)direct.configure(d,64*f,f);HermiteTanhBlock<512>clip;CubicTanhLut<512,true>lut;float up[512],sat[512];
 for(int i=0;i<n;i+=64){int z=std::min(64,n-i);a.process(x+i,up,z);std::copy(up,up+z*f,sat);float knee=i>=16?knees[i-16]:.9f;bool constant=true;for(int j=1;j<=z;++j)if((i+j>=16?knees[std::min(n-1,i+j-16)]:.9f)!=knee)constant=false;if(constant)clip.softClip(sat,z*f,knee);else for(int j=0;j<z*f;++j){int ix=i+j/f-16;float ka=ix>=0?knees[ix]:.9f,kb=ix+1>=0?knees[ix+1]:.9f;float k=float(double(ka)+(double(kb)-ka)*double(j%f)/f);sat[j]=softClipWithTanh(sat[j],k,lut);}if(f==2){direct.process(sat,out+i,z*f);continue;}for(int j=0;j<z;++j)out[i+j]=b.process(x[i+j],up+j*f,sat+j*f,8.f);}
 counts[0]=uint64_t(n)*d.size();counts[1]=b.baseMAC;counts[2]=b.eventMAC();counts[3]=b.directMAC;counts[4]=b.fallback;counts[5]=b.eventCount();counts[6]=b.admittedFallback;counts[7]=b.omitted;counts[8]=b.drainFrames;if(f==2){counts[3]=uint64_t(n)*d.size();counts[4]=n;}
}
