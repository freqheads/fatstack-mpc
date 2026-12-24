#include <dsp_lab/runtime_cmsis_stereo_blocks_f32.hpp>
#include <array>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <limits>
#include <cmath>
using namespace dsp_lab::runtime;
static uint64_t words=0,mismatches=0,calls=0,hash=1469598103934665603ull;
static void compare(float a,float b){uint32_t x,y;std::memcpy(&x,&a,4);std::memcpy(&y,&b,4);++words;mismatches+=x!=y;hash=(hash^y)*1099511628211ull;}
int main(){
 for(unsigned stride:{1u,2u,4u,8u})for(unsigned scenario=0;scenario<4;++scenario){
  std::vector<float> coeff(33);for(int j=0;j<33;++j)coeff[j]=float((j%9)-4)*0.003f;
  CmsisFirF32 ref[2];for(auto& r:ref)r.configure(coeff,512,stride);
  CmsisStereoBlocksF32 grouped;grouped.configure(coeff,512,stride);
  for(unsigned g=0;g<128;++g){
   if(g==63){for(auto& r:ref)r.reset();grouped.reset();}
   float in[2][3][512]={},a[2][3][512]={},b[2][3][512]={};
   std::size_t ns[3]={stride,37*stride,64*stride};
   for(unsigned c=0;c<2;++c)for(unsigned k=0;k<3;++k)for(unsigned j=0;j<ns[k];++j){
    float v=float(int((g*29+k*7+j*13+c*17)%97)-48)*0.025f;
    if(g<2||g>118)v=0;
    if(scenario==1 && g<60)v=float(int((g*29+k*7+j*13)%97)-48)*0.025f;
    if(scenario==2)v=((j+c)%2)?-0.f:std::numeric_limits<float>::denorm_min();
    if(scenario==3 && g==42 && c==0 && j==0)v=k==0?std::numeric_limits<float>::infinity():std::numeric_limits<float>::quiet_NaN();
    in[c][k][j]=v;
   }
   // Original channel-major execution, unchanged block lengths.
   for(unsigned c=0;c<2;++c)for(unsigned k=0;k<3;++k){if(!ref[c].process(in[c][k],a[c][k],ns[k]))return 2;++calls;}
   const float* l[3]={in[0][0],in[0][1],in[0][2]};const float* r[3]={in[1][0],in[1][1],in[1][2]};
   float* ol[3]={b[0][0],b[0][1],b[0][2]};float* orr[3]={b[1][0],b[1][1],b[1][2]};
   if(!grouped.process(l,r,ol,orr,ns,3))return 3;
   for(unsigned c=0;c<2;++c)for(unsigned k=0;k<3;++k)for(unsigned j=0;j<ns[k]/stride;++j)compare(a[c][k][j],b[c][k][j]);
  }
 }
 // Falsify one-call fusion by concatenating L and R in one stream.
 CmsisFirF32 left,right,fused;for(auto* x:{&left,&right,&fused})x->configure({0.5f,0.25f,0.125f},16);
 float l[8]={},r[8]={},lo[8],ro[8],joined[16]={},fo[16];l[7]=1;joined[7]=1;
 left.process(l,lo,8);right.process(r,ro,8);fused.process(joined,fo,16);
 unsigned contaminated=0;for(int i=0;i<8;++i)contaminated+=std::memcmp(&ro[i],&fo[8+i],4)!=0;
 std::printf("{\"compared_words\":%llu,\"word_mismatches\":%llu,\"baseline_cmsis_calls\":%llu,\"grouped_cmsis_calls\":%llu,\"output_fnv1a64\":\"%016llx\",\"fused_right_mismatches\":%u,\"fused_right_first\":%.9g,\"independent_right_first\":%.9g}\n",words,mismatches,calls,calls,hash,contaminated,fo[8],ro[0]);
 return mismatches||!contaminated?1:0;
}
