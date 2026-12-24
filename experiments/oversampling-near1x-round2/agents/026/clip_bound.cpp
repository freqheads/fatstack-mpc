#include <dsp_lab/runtime_dynamics.hpp>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cassert>
int main(){std::uint32_t r=1234;float peak=0;unsigned long long n=0,bad=0;for(int k=0;k<=1000;++k)for(int j=0;j<20000;++j){r=r*1664525u+1013904223u;float x;std::memcpy(&x,&r,4);float y=dsp_lab::runtime::softClip(x,float(k)/1000.f);++n;peak=std::fmax(peak,std::fabs(y));if(!std::isfinite(y)||std::fabs(y)>1.f)++bad;}assert(!bad);std::printf("{\"samples\":%llu,\"violations_above_one\":%llu,\"observed_peak\":%.9g}\n",n,bad,peak);}
