#include <dsp_lab/runtime_knee_segments.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cmath>
static std::uint32_t words(float x){std::uint32_t u;std::memcpy(&u,&x,4);return u;}
static float real(std::uint32_t u){float x;std::memcpy(&x,&u,4);return x;}
int main(){
 std::array<float,128> ring{};std::array<float,512> output{};
 std::uint64_t checked=0,bad=0,negative=0,segments=0,constantFrames=0,nonfinite=0,resets=0,wraps=0;
 const float special[]={0.f,-0.f,1.e-40f,-1.e-40f,INFINITY,-INFINITY,real(0x7fc01234),real(0xffc05678),.1f,.9f,1.f};
 for(unsigned round=0;round<1200;++round){if(round%73==0){ring={};++resets;}
  for(unsigned i=0;i<128;++i){
   switch(round%6){
   case 0:ring[i]=(i%31<27)?.7f:float(.1+double(i)*.003);break;
   case 1:ring[i]=float(.01+double((i*17+round)%997)*.001);break;
   case 2:ring[i]=special[(i+round)%11];break;
   case 3:ring[i]=(i%17<15)?.3f:float(.11+double(round%17)*.013);break;
   case 4:ring[i]=float(std::sin(double(i+round)*.137));break;
   default:ring[i]=(i%19<16)?1.e-38f:float(.17+double(i)*.0031);break;
   }
  }
  for(unsigned count:{1u,37u,64u})for(unsigned factor:{2u,4u,8u}){
   const unsigned start=(round*37)%128;if(start+count>=128)++wraps;
   auto get=[&](std::size_t n){return ring[(start+n)&127];};
   std::size_t constants=0;segments+=dsp_lab::runtime::renderKneeSegments(get,count,factor,output.data(),&constants);constantFrames+=constants;
   for(unsigned n=0;n<count;++n){const float a=get(n),b=get(n+1);
    for(unsigned phase=0;phase<factor;++phase){const float expected=float(double(a)+(double(b)-a)*double(phase)/factor);
     const float wrong=a+(b-a)*(float(phase)/float(factor));
     ++checked;bad+=words(expected)!=words(output[n*factor+phase]);negative+=words(wrong)!=words(expected);nonfinite+=!std::isfinite(expected);
    }
   }
  }
 }
 char line[1024];std::snprintf(line,sizeof(line),"{\"checked\":%llu,\"mismatches\":%llu,\"changed_expression_mismatches\":%llu,\"segments\":%llu,\"constant_frames\":%llu,\"nonfinite_words\":%llu,\"resets\":%llu,\"wraps\":%llu}\n",(unsigned long long)checked,(unsigned long long)bad,(unsigned long long)negative,(unsigned long long)segments,(unsigned long long)constantFrames,(unsigned long long)nonfinite,(unsigned long long)resets,(unsigned long long)wraps);
 std::fputs(line,stdout);std::fputs(line,stderr);return bad||!negative;
}
