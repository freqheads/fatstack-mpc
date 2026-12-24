#include <dsp_lab/runtime_stereo_phase_f32.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <cstring>
using K=dsp_lab::runtime::CmsisFirF32;
int main(){std::uint64_t words=0,mismatch=0,reader=0,reference=0,blocks=0;unsigned state=9127;
for(int factor:{2,4,8})for(int scenario=0;scenario<6;++scenario){
 auto taps=fatstackGuardband::taps(factor);std::vector<float> down(taps.begin(),taps.end()),up;
 for(auto t:taps)up.push_back(float(float(t*factor)));
 dsp_lab::runtime::PolyphaseFirF32<K> base[2];dsp_lab::runtime::StereoPhaseF32<K> candidate;K decA[2],decB[2];
 candidate.configure(up,factor,64);
 for(int c=0;c<2;++c){base[c].configure(up,factor,64);decA[c].configure(down,64*factor,factor);decB[c].configure(down,64*factor,factor);}
 dsp_lab::runtime::HermiteTanhBlock<512> clip;
 for(int step=0;step<160;++step){int count=step%3==0?1:step%3==1?37:64;
  if(step==73){candidate.reset();for(int c=0;c<2;++c){base[c].reset();decA[c].reset();decB[c].reset();}}
  std::array<std::array<double,2>,64> frames{};float in[2][64]{},a[2][512]{},b[2][512]{},oa[2][64]{},ob[2][64]{};
  for(int n=0;n<count;++n)for(int c=0;c<2;++c){state=1664525u*state+1013904223u;double x=(int(state>>8)-8388608)/4194304.;
   if(step<5||step>140)x=0;
   if(scenario==1)x=c?-x:x;
   if(scenario==2&&c)x=frames[n][0];
   if(scenario==3)x=(n+c)%2?-0.:0.;
   if(scenario==4&&step<80&&c)x=frames[n][0];
   if(scenario==5)x=std::ldexp(x,-135);
   frames[n][c]=x;
  }
  for(int c=0;c<2;++c){for(int n=0;n<count;++n){in[c][n]=float(frames[n][c]);++reference;}if(!base[c].process(in[c],a[c],count))return 2;}
  if(!candidate.process([&](std::size_t n){++reader;return frames[n];},b[0],b[1],count))return 3;
  for(int c=0;c<2;++c){for(int n=0;n<count*factor;++n){++words;if(std::memcmp(&a[c][n],&b[c][n],4))++mismatch;}
   float knee=.5f+float(step%11)*.03f;clip.softClip(a[c],count*factor,knee);clip.softClip(b[c],count*factor,knee);
   decA[c].process(a[c],oa[c],count*factor);decB[c].process(b[c],ob[c],count*factor);
   for(int n=0;n<count;++n){++words;if(std::memcmp(&oa[c][n],&ob[c][n],4))++mismatch;}
  }++blocks;
 }
}
std::cout<<"{\"blocks\":"<<blocks<<",\"words\":"<<words<<",\"mismatches\":"<<mismatch<<",\"source_frame_visits_reference\":"<<reference<<",\"source_frame_visits_candidate\":"<<reader<<"}\n";
return mismatch?1:0;
}
