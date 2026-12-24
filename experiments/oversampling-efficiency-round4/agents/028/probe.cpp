#include <dsp_lab/runtime_paired_grid_bound.hpp>
#include "GuardbandCoefficients.h"
#include <vector>
#include <cmath>
#include <cstdio>
#include <cstdarg>
#include <algorithm>
#include <limits>
using dsp_lab::runtime::PairedGridBound;
static void report(const char* f,...){va_list a,b;va_start(a,f);va_copy(b,a);std::vprintf(f,a);std::vfprintf(stderr,f,b);va_end(b);va_end(a);}
static double clip(double x,double k){double a=std::abs(x);return a<=k?x:std::copysign(k+(1-k)*std::tanh((a-k)/(1-k)),x);}
static double knee(int c,double t){if(c==5)return .3+.5*std::clamp((t-128)/512.,0.,1.);return .7;}
int main(){
 auto lo=fatstackGuardband::taps(4),hi=fatstackGuardband::taps(8);auto b=PairedGridBound::configure(lo,hi);
 int violations=0,naiveFailures=0,zeroPermits=0;double maxRatio=0,maxPeak=0;long total=0;
 for(int c=0;c<6;++c)for(int ch=0;ch<2;++ch){
  const int N=1024;std::vector<double>x(N);double peak=0,slope=c==5?.5/512:0;
  for(int n=0;n<N;++n){if(n>=128&&n<768){double sign=ch?-1:1;
   if(c==1)x[n]=sign*.0001;
   if(c==2)x[n]=sign*(.27+.15*std::sin(2*3.141592653589793*.431*n));
   if(c==3)x[n]=sign*(.7+2*std::sin(2*3.141592653589793*.477*n));
   if(c==4)x[n]=sign*(n%2?1.7:-1.7);
   if(c==5)x[n]=sign*(.23+1.2*std::sin(2*3.141592653589793*.393*n));
  }peak=std::max(peak,std::abs(x[n]));}
  auto render=[&](int f,const std::vector<double>&h){std::vector<double>u(N*f),y(N);
   for(int s=0;s<N*f;++s){double v=0;for(int k=s%f;k<int(h.size());k+=f){int n=(s-k)/f;if(n>=0&&n<N)v+=(f*h[k])*x[n];}u[s]=clip(v,knee(c,double(s)/f-16));}
   for(int n=0;n<N;++n)for(int k=0;k<int(h.size());++k){int s=f*n-k;if(s>=0)y[n]+=h[k]*u[s];}return y;};
  auto a=render(4,lo),z=render(8,hi);double err=0,sum=0;for(int n=0;n<N;++n){double e=std::abs(a[n]-z[n]);err=std::max(err,e);sum+=e*e;}
  double bound=b.error(peak,slope);if(err>bound+1e-12)++violations;if(err>1e-12)++naiveFailures;if(b.permits(peak,slope,0))++zeroPermits;
  if(bound>0)maxRatio=std::max(maxRatio,err/bound);maxPeak=std::max(maxPeak,err);total+=N;
  report("case %d channel %d frames %d peak %.17g slope %.17g error_peak %.17g error_rms %.17g bound %.17g\n",c,ch,N,peak,slope,err,std::sqrt(sum/N),bound);
 }
 int rejects=0;for(auto p:{std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity(),-1.}){if(!b.permits(p,0,1))++rejects;if(!b.permits(1,p,1))++rejects;if(!b.permits(1,0,p))++rejects;}
 try{PairedGridBound::configure({1,2},{1});}catch(...){++rejects;}
 report("SUMMARY words %ld violations %d naive_zero_bound_failures %d zero_budget_permits %d invalid_rejections %d peak_weight %.17g slope_weight %.17g max_residual %.17g max_error_bound_ratio %.17g\n",total,violations,naiveFailures,zeroPermits,rejects,b.peakWeight,b.kneeSlopeWeight,maxPeak,maxRatio);
 return violations||naiveFailures==0||rejects!=10;
}
