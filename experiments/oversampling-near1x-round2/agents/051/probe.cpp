#include <dsp_lab/runtime_knee_interval.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
extern "C" void run(const float*x,const float*k,int size,int factor,double*out) {
 std::vector<double> h(32*factor+1);double total=0;
 const double pi=3.14159265358979323846;
 for(int i=0;i<int(h.size());++i){double t=i-double(h.size()-1)/2,cut=.46/factor;h[i]=(t==0?2*cut:sin(2*pi*cut*t)/(pi*t))*(.42-.5*cos(2*pi*i/(h.size()-1))+.08*cos(4*pi*i/(h.size()-1)));total+=h[i];}
 std::vector<float> hf(h.size());for(int i=0;i<int(h.size());++i)hf[i]=float(h[i]/total*factor);
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(hf,factor,64);
 std::vector<float> hi(64*factor),ks(64*factor);
 for(int start=0;start<size;start+=64){int count=std::min(64,size-start);up.process(x+start,hi.data(),count);float lo=1,high=0,a=0;
 for(int n=0;n<count;++n){int ia=start+n-16,ib=ia+1;float ka=ia>=0?k[ia]:.9f,kb=ib>=0?k[ib]:.9f;for(int p=0;p<factor;++p){int j=n*factor+p;ks[j]=float(double(ka)+(double(kb)-ka)*double(p)/factor);lo=std::min(lo,ks[j]);high=std::max(high,ks[j]);a=std::max(a,std::abs(hi[j]));}}
 float upper=dsp_lab::runtime::kneeArgumentUpper(a,lo,high);float stale=dsp_lab::runtime::kneeArgumentUpper(a,ks[0],ks[0]);
 for(int j=0;j<count*factor;++j){float v=hi[j],kn=ks[j],span=1-kn,z=span>0?std::max(0.f,(std::abs(v)-kn)/span):0.f;
 float exact=dsp_lab::runtime::softClip(v,kn);float poly=std::abs(v)<kn?v:span>0?std::copysign(std::fma(dsp_lab::runtime::tanhLocalPolynomial(z),span,kn),v):std::clamp(v,-1.f,1.f);
 auto r=out+size_t(start*factor+j)*8;r[0]=z;r[1]=upper;r[2]=stale;r[3]=exact;r[4]=poly;r[5]=kn;r[6]=v;r[7]=span;
 }
 }
}
