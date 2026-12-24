#pragma once
#include <algorithm>
#include <cmath>
namespace dsp_lab::runtime {
// Callable integral and curve, current/previous finite samples. Ownership local,
// reset previous=0. Adds one-half sample linear delay at this API's rate.
template<class Integral,class Curve> double adaaFirst(double x,double previous,Integral integral,Curve curve){
 const double delta=x-previous;
 if(std::abs(delta)<=1e-7*std::max({1.,std::abs(x),std::abs(previous)}))return curve(.5*(x+previous));
 return (integral(x)-integral(previous))/delta;
}
inline double logCoshStable(double x){const double a=std::abs(x);return a+std::log1p(std::exp(-2*a))-std::log(2.);}
}
