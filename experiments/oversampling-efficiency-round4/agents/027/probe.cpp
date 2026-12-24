#include <dsp_lab/runtime_curvature_quadrature.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include "DynamicsMath.h"
#include "FastApproxMath.h"
#include <iostream>
#include <iomanip>
#include <sstream>
#include <array>
#include <cstring>
using B=dsp_lab::runtime::CurvatureQuadratureBudget;
using K=dsp_lab::runtime::CmsisFirF32;
double clip(double x,double k){double a=std::abs(x);return a<=k?x:std::copysign(k+(1-k)*std::tanh((a-k)/(1-k)),x);}
double trap(double a,double b,double k,unsigned n){double sum=(clip(a,k)+clip(b,k))*.5;for(unsigned j=1;j<n;++j)sum+=clip(a+(b-a)*double(j)/n,k);return sum/n;}
struct Path{dsp_lab::runtime::PolyphaseFirF32<K> up;K down;int f;dsp_lab::runtime::HermiteTanhBlock<512> cl;
Path(int n):f(n){auto t=fatstackGuardband::taps(f);std::vector<float> u,d(t.begin(),t.end());for(auto x:t)u.push_back(float(float(x*f)));up.configure(u,f,64);down.configure(d,64*f,f);}
float process(float x,float k){float h[8],o;up.process(&x,h,1);cl.softClip(h,f,k);down.process(h,&o,f);return fatstackDynamics::multiply(o,fatstackMath::decibels(-.1f));}};
int main(){std::ostringstream report;unsigned checks=0,violations=0,rejections=0;double maxratio=0,maxquaderr=0;
for(double k:{.2,.5,.9})for(double a:{-2.,-.8,-.01,0.,.23,.8,2.})for(double b:{-1.7,-.3,0.,.17,1.3})for(unsigned n:{2u,4u,8u}){
 auto z=B::evaluate(a,b,k,k,2,n);double diff=std::abs(trap(a,b,k,2)-trap(a,b,k,n));++checks;
 if(!z.valid||diff>z.bound+1e-14)++violations;if(z.bound>0)maxratio=std::max(maxratio,diff/z.bound);
 // Independent fine quadrature validates only this affine-segment model.
 double fine=trap(a,b,k,32768);maxquaderr=std::max(maxquaderr,std::abs(fine-trap(a,b,k,2)));
}
for(auto z:{B::evaluate(0.,1.,.5,.6,2,8),B::evaluate(NAN,1.,.5,.5,2,8),B::evaluate(0.,INFINITY,.5,.5,2,8),B::evaluate(0.,1.,0.,0.,2,8),B::evaluate(0.,1.,.5,.5,0,8)}){++checks;if(!z.valid&&std::isinf(z.bound))++rejections;else++violations;}
report<<std::setprecision(17)<<"{\"affine_checks\":"<<checks<<",\"bound_violations\":"<<violations<<",\"invalid_rejections\":"<<rejections<<",\"maximum_diff_over_budget\":"<<maxratio<<",\"maximum_2x_affine_quadrature_error\":"<<maxquaderr<<",\"fir_cases\":[";
std::uint64_t totaldifferent=0;
for(int which=0;which<3;++which){Path p[2]={Path(2),Path(8)},r[2]={Path(2),Path(8)};double ss=0,peak=0;unsigned diffwords=0;unsigned zerobudget=0,rejected=0;
 for(unsigned j=0;j<4096;++j){for(int c=0;c<2;++c){double phase=6.283185307179586*(c?.433:.417)*j;float x=j<512||j>=3072?0.f:float((which==0?.2:.7)*std::sin(phase)+(which==1?.65:0));float knee=which==2?float(.3+.5*double(j%257)/256):.9f;
  double nextk=which==2?double(float(.3+.5*double((j+1)%257)/256)):double(knee);double phaseNext=6.283185307179586*(c?.433:.417)*(j+1);float xn=j+1<512||j+1>=3072?0.f:float((which==0?.2:.7)*std::sin(phaseNext)+(which==1?.65:0));auto b=B::evaluate(x,xn,knee,nextk,2,8);if(!b.valid)++rejected;else if(b.bound==0)++zerobudget;
  float a=(c?r[0]:p[0]).process(x,knee),bval=(c?r[1]:p[1]).process(x,knee);double d=double(a)-bval;ss+=d*d;peak=std::max(peak,std::abs(d));if(std::memcmp(&a,&bval,4))++diffwords;}}
 totaldifferent+=diffwords;if(which)report<<",";report<<"{\"case\":"<<which<<",\"stereo_words\":8192,\"different_words\":"<<diffwords<<",\"raw_rms\":"<<std::sqrt(ss/8192)<<",\"raw_peak\":"<<peak<<",\"zero_model_budgets\":"<<zerobudget<<",\"rejected_knee_changes\":"<<rejected<<"}";}
report<<"],\"total_fir_different_words\":"<<totaldifferent<<"}\n";std::cout<<report.str();std::cerr<<report.str();return violations||rejections!=5||!totaldifferent;}
