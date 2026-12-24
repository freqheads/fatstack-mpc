#include <dsp_lab/runtime_paired_load_fir.hpp>
#include "GuardbandCoefficients.h"
#include <vector>
#include <cmath>
#include <cfloat>
#include <cstdio>
#include <cstring>
#include <cstdint>
__attribute__((noinline)) float ordered(const float*x,const float*c,size_t n){float a=0;for(size_t k=0;k<n;++k)a+=x[k]*c[k];return a;}
__attribute__((noinline)) float preadd(const float*x,const float*c,size_t n){float a=0;size_t k=0;for(;k<n/2;++k)a+=(x[k]+x[n-1-k])*c[k];if(n%2)a+=x[k]*c[k];return a;}
int main(){unsigned mismatches=0,old=0,cases=0;double peak=0,oldpeak=0;uint64_t hash=1469598103934665603ULL;
 for(int factor:{2,4,8}){auto taps=fatstackGuardband::taps(factor);std::vector<float>b(taps.begin(),taps.end());std::vector<float>x(b.size(),0),scratch(b.size());
 for(int t=0;t<4096;++t){for(size_t k=x.size()-1;k>0;--k)x[k]=x[k-1];x[0]=t<3072?float(.99*std::sin(t*.731)):0;
 float a=ordered(x.data(),b.data(),b.size()),p=dsp_lab::runtime::pairedLoadFir(x.data(),b.data(),scratch.data(),b.size()),o=preadd(x.data(),b.data(),b.size());
 mismatches+=std::memcmp(&a,&p,4)!=0;old+=std::memcmp(&a,&o,4)!=0;peak=std::fmax(peak,std::fabs(double(a)-p));oldpeak=std::fmax(oldpeak,std::fabs(double(a)-o));uint32_t u;std::memcpy(&u,&p,4);hash=(hash^u)*1099511628211ULL;++cases;}}
 float x[2]={FLT_MAX,FLT_MAX},c[2]={.25f,.25f},s[2];float a=ordered(x,c,2),p=dsp_lab::runtime::pairedLoadFir(x,c,s,2),o=preadd(x,c,2);
 printf("{\"windows\":%u,\"candidate_bit_mismatches\":%u,\"candidate_peak\":%.17g,\"old_preadd_mismatches\":%u,\"old_preadd_peak\":%.17g,\"ordered_overflow_finite\":%s,\"paired_overflow_finite\":%s,\"old_preadd_overflow_infinite\":%s,\"output_fnv1a_u32\":\"%016llx\"}\n",cases,mismatches,peak,old,oldpeak,std::isfinite(a)?"true":"false",std::isfinite(p)?"true":"false",std::isinf(o)?"true":"false",(unsigned long long)hash);
}
