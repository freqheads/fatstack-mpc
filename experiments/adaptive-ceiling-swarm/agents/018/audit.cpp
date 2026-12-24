#include <cmath>
#include <vector>
#include <cstdio>
#include <algorithm>
#include <cstring>
int main(){
constexpr double pi=3.14159265358979323846;
for(int f:{2,4,8}){
std::vector<double> h(32*f+1);double total=0;
for(size_t k=0;k<h.size();++k){double t=double(k)-double(h.size()-1)/2;double cutoff=.46/f;h[k]=(t==0?2*cutoff:std::sin(2*pi*cutoff*t)/(pi*t))*(.42-.5*std::cos(2*pi*k/(h.size()-1))+.08*std::cos(4*pi*k/(h.size()-1)));total+=h[k];}for(auto&t:h)t/=total;
std::vector<double> g(65);for(int n=0;n<65;++n)for(int k=0;k<int(h.size());++k){int j=n*f-k;if(j>=0&&j<int(h.size()))g[n]+=f*h[k]*h[j];}
int zeros=0,zeroPhases=0;for(auto t:h)zeros+=t==0;
for(int p=0;p<f;++p){bool zero=true;for(size_t k=p;k<h.size();k+=f)zero&=(h[k]*f==0);zeroPhases+=zero;}
int gz=0;for(auto t:g)gz+=t==0;
int mismatches=0;double peakError=0;
for(auto coeffs:{h,g})for(int n=0;n<1000;++n){double a=0,b=0;for(size_t k=0;k<coeffs.size();++k){double x=std::sin((n-int(k))*.347)+((n-int(k))==0?1.:0.);a+=x*coeffs[k];if(coeffs[k]!=0)b+=x*coeffs[k];}mismatches+=std::memcmp(&a,&b,8)!=0;peakError=std::max(peakError,std::abs(a-b));}
printf("{\"factor\":%d,\"interpolation_taps\":%zu,\"exact_zero_taps\":%d,\"all_zero_phases\":%d,\"fused_taps\":65,\"fused_exact_zero_taps\":%d,\"endpoint\":%.17g,\"fused_endpoint\":%.17g,\"dense_sparse_unequal\":%d,\"peak_error\":%.17g}\n",f,h.size(),zeros,zeroPhases,gz,h[0],g[0],mismatches,peakError);
}}
