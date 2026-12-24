#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_cmsis_fir.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <limits>
#include <cstring>
#include <cmath>
#include <vector>
#include <cfenv>
using namespace dsp_lab::runtime;
template<class T,class K> void run(const char* type,int factor,unsigned stride){
 auto raw=fatstackGuardband::taps(factor);std::vector<T> c(raw.begin(),raw.end());
 K k,ref;k.configure(c,512,stride);ref.configure(c,512,stride);
 const bool reset=k.canonicalZeroHistory();std::vector<T>x(stride,0),y(stride),z(stride);x[0]=1;
 k.process(x.data(),y.data(),stride);bool impulseRejected=!k.canonicalZeroHistory();
 std::fill(x.begin(),x.end(),0);double peak=0;unsigned blocks=0;int zeroWords=0;
 while(!k.canonicalZeroHistory()&&blocks<1024){k.process(x.data(),y.data(),stride);for(unsigned j=0;j<1;++j)peak=std::max(peak,std::abs(double(y[j])));++blocks;}
 bool drained=k.canonicalZeroHistory();int unequal=0;
 for(int i=0;i<70;++i){k.process(x.data(),y.data(),stride);ref.process(x.data(),z.data(),stride);unequal+=std::memcmp(y.data(),z.data(),sizeof(T))!=0;T q=0;zeroWords+=std::memcmp(y.data(),&q,sizeof(T))==0;}
 // Resume without clearing drained state versus a freshly reset control.
 x[0]=T(.125);k.process(x.data(),y.data(),stride);ref.process(x.data(),z.data(),stride);unequal+=std::memcmp(y.data(),z.data(),sizeof(T))!=0;
 for(int i=0;i<70;++i){x[0]=T(0);k.process(x.data(),y.data(),stride);ref.process(x.data(),z.data(),stride);unequal+=std::memcmp(y.data(),z.data(),sizeof(T))!=0;}
 auto negative=[&](T v){k.reset();std::fill(x.begin(),x.end(),T(0));x[stride-1]=v;k.process(x.data(),y.data(),stride);return !k.canonicalZeroHistory();};
 bool sz=negative(T(-0.0)),sub=negative(std::numeric_limits<T>::denorm_min()),nan=negative(std::numeric_limits<T>::quiet_NaN()),inf=negative(std::numeric_limits<T>::infinity());
 k.reset();bool recover=k.canonicalZeroHistory();c[0]=std::numeric_limits<T>::infinity();k.configure(c,512,stride);bool coeff=!k.canonicalZeroHistory();
 std::cout<<"{\"type\":\""<<type<<"\",\"factor\":"<<factor<<",\"stride\":"<<stride<<",\"taps\":"<<c.size()<<",\"reset\":"<<reset<<",\"impulse_rejected\":"<<impulseRejected<<",\"zero_input_tail_peak\":"<<peak<<",\"drain_blocks\":"<<blocks<<",\"drain_bound_blocks\":"<<(c.size()-1+stride-1)/stride<<",\"drained\":"<<drained<<",\"future_and_resume_unequal\":"<<unequal<<",\"positive_zero_outputs\":"<<zeroWords<<",\"signed_zero_rejected\":"<<sz<<",\"subnormal_rejected\":"<<sub<<",\"nan_rejected\":"<<nan<<",\"inf_rejected\":"<<inf<<",\"reset_recovers\":"<<recover<<",\"nonfinite_coeff_rejected\":"<<coeff<<"}\n";
}
int main(){if(std::fegetround()!=FE_TONEAREST)return 3;for(int f:{2,4,8})for(unsigned s:{1u,unsigned(f)}){run<float,CmsisFirF32>("f32",f,s);run<double,CmsisFirF64>("f64",f,s);}}
