#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <cstring>
#include <limits>
#include <cmath>
using K=dsp_lab::runtime::CmsisFirF32;
using U=dsp_lab::runtime::PolyphaseFirF32<K>;
unsigned bits(float x){unsigned b;std::memcpy(&b,&x,4);return b;}
struct Path {U up;K down;int f;dsp_lab::runtime::HermiteTanhBlock<512> block;dsp_lab::runtime::CubicTanhLut<512,true> lut;
Path(int factor):f(factor){auto t=fatstackGuardband::taps(f);std::vector<float>d(t.begin(),t.end()),u=d;for(auto& v:u)v=float(double(v)*f);up.configure(u,f,64);down.configure(d,64*f,f);}
void reset(){up.reset();down.reset();}
bool negative(const Path& p){return up.copyNegatedSignalStateFrom(p.up)&&down.copyNegatedSignalStateFrom(p.down);}
void run(const float* x,float* y,int n,float knee,bool ramp){float hi[512];up.process(x,hi,n);if(ramp){for(int i=0;i<n*f;++i)hi[i]=dsp_lab::runtime::softClipWithTanh(hi[i],float(double(knee)+(0.93-double(knee))*double(i)/(n*f)),lut);}else block.softClip(hi,n*f,knee);down.process(hi,y,n*f);}
};
int main(){
for(int f:{2,4,8})for(int mode=0;mode<6;++mode){Path l(f),r(f),transport(f);unsigned mismatches=0,numeric=0,stateMismatch=0,firstA=0,firstB=0;int first=-1,frames=0;for(int b=0;b<36;++b){int n=b%3==0?1:b%3==1?37:64;float x[64],neg[64],a[64],z[64];for(int i=0;i<n;++i){int at=frames+i;float v=(at<40||at>1000)?0.f:float(2.2*std::sin(at*.173)+.3*std::cos(at*.791));if(mode==1)v=std::copysign(0.f,at%2?-1.f:1.f);if(mode==2&&at==41)v=std::numeric_limits<float>::infinity();if(mode==2&&at==42)v=std::numeric_limits<float>::quiet_NaN();x[i]=v;neg[i]=-v;}
if(mode==3&&b==19){l.reset();r.reset();transport.reset();}
l.run(x,a,n,.72f,b%2);r.run(neg,z,n,.72f,b%2);
for(int i=0;i<n;++i){float candidate=-a[i];if(mode==4){candidate=float(double(candidate)*.7);z[i]=float(double(z[i])*.7);}if(mode==5){candidate=float(double(candidate)*1.1);z[i]=float(double(z[i])*.7);}if(bits(candidate)!=bits(z[i])){++mismatches;if(first<0){first=frames+i;firstA=bits(candidate);firstB=bits(z[i]);}if(candidate!=z[i])++numeric;}}
if(!transport.negative(l))return 2;
// Compare transported state against independent right state using a divergent next block.
Path oracle(f);oracle.up.copySignalStateFrom(r.up);oracle.down.copySignalStateFrom(r.down);float next[7]={.1f,-.4f,.9f,0.f,-0.f,.3f,0.f},t[7],o[7];transport.run(next,t,7,.61f,true);oracle.run(next,o,7,.61f,true);for(int i=0;i<7;++i)if(bits(t[i])!=bits(o[i]))++stateMismatch;
frames+=n;}
std::cout<<"{\"factor\":"<<f<<",\"mode\":"<<mode<<",\"frames\":"<<frames<<",\"output_word_mismatches\":"<<mismatches<<",\"numeric_mismatches\":"<<numeric<<",\"transport_continuation_word_mismatches\":"<<stateMismatch<<",\"first_frame\":"<<first<<",\"candidate_bits\":"<<firstA<<",\"baseline_bits\":"<<firstB<<"}\n";
}
// Isolate clipping oddness: NaN sanitization maps both signs to +0.
dsp_lab::runtime::HermiteTanhBlock<512> clip;for(float v:{0.f,-0.f,.8f,-.8f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()}){float a[4]={v,v,v,v},b[4]={-v,-v,-v,-v};clip.softClip(a,4,.7f);clip.softClip(b,4,.7f);std::cout<<"{\"clip_input_bits\":"<<bits(v)<<",\"negative_output_bits\":"<<bits(-a[0])<<",\"right_output_bits\":"<<bits(b[0])<<"}\n";}
}
