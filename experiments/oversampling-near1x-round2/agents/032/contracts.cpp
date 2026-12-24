#include <dsp_lab/runtime_residual_adaa.hpp>
#include <cassert>
#include <cmath>
int main(){using dsp_lab::runtime::ResidualAdaaFirstOrder;ResidualAdaaFirstOrder a;double p=0;for(int i=0;i<10000;++i){double x=std::sin(.017*i);auto r=[](double z){return z;};auto f=[](double z){return .5*z*z;};assert(std::abs(a.process(x,r,f,true)-(x+p))<1e-10);p=x;}a.reset();assert(a.process(1.,[](double){return 0.;},[](double){return 0.;},true)==.5);a.reset();assert(a.process(1.,[](double){return 0.;},[](double){return 0.;},false)==1.);assert(dsp_lab::runtime::stableLogCosh(0)==0);assert(std::isfinite(dsp_lab::runtime::stableLogCosh(1000)));}
