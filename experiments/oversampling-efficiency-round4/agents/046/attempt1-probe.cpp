
#include <dsp_lab/runtime_halfband_chain.hpp>
#include "coeffs.hpp"
#include <iostream>
#include <cstring>
#include <cmath>
int main(){int failures=0;unsigned checks=0,nonzero=0;for(int factor:{2,4,8}){
 auto ts=coefficients(factor);dsp_lab::runtime::HalfbandChain chain;chain.configure(ts);
 std::vector<dsp_lab::runtime::FirF32> u(ts.size()),d(ts.size());unsigned n=1;
 for(unsigned s=0;s<ts.size();++s){auto h=ts[s];for(auto& v:h)v*=2;u[s].configure(h,2*n);d[s].configure(ts[s],2*n,2);n*=2;}
 for(int frame=0;frame<1280;++frame){if(frame==256){chain.reset();for(auto& f:u)f.reset();for(auto& f:d)f.reset();}
 float input=frame<256?(frame==0?1.f:0.f):float(.7*std::sin(frame*2.84)+.1*std::sin(frame*.17));
 float out=0;chain.process(input,out);std::array<float,8>a{},b{};a[0]=input;n=1;
 for(unsigned s=0;s<ts.size();++s){for(unsigned i=n;i-->0;){a[2*i]=a[i];a[2*i+1]=0;}u[s].process(a.data(),b.data(),n*2);n*=2;std::copy_n(b.data(),n,a.data());}
 for(unsigned s=ts.size();s-->0;){d[s].process(a.data(),b.data(),n);n/=2;std::copy_n(b.data(),n,a.data());}
 ++checks;if(std::memcmp(&out,a.data(),4))++failures;if(out!=0)++nonzero;
 }
 }
 std::cout<<"{\"checks\":"<<checks<<",\"mismatches\":"<<failures<<",\"nonzero\":"<<nonzero<<"}\n";
 return failures!=0;
}