#include <dsp_lab/runtime_adaa1.hpp>
#include <cassert>
#include <cmath>
int main(){for(double a:{-4.,-1.,-.1,0.,.1,1.,4.})for(double b:{-3.,-.1,0.,.1,3.})assert(std::abs(dsp_lab::runtime::adaaFirst(a,b,[](double x){return x*x/2;},[](double x){return x;})-(a+b)/2)<1e-12);assert(std::isfinite(dsp_lab::runtime::logCoshStable(1e30)));assert(std::abs(dsp_lab::runtime::logCoshStable(0))<1e-15);}
