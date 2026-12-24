#include "dsp_lab/runtime_witness_classes.hpp"
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
using namespace dsp_lab::runtime;
static float from(std::uint32_t u) {float x;std::memcpy(&x,&u,4);return x;}
static unsigned checks=0;
static void check(bool b) {++checks;if(!b) std::abort();}
int main(){
 auto before=witnessEnvironment(); WitnessPolicy p{before,WitnessArithmetic::explicitSeparate};
 const std::uint32_t words[]={0,0x80000000U,1,0x80000001U,0x007fffffU,0x807fffffU,0x00800000U,0x80800000U,0x3f000000U,0xbf000000U,0x3f800000U,0x7f800000U,0xff800000U,0x7fc00001U,0xffc00001U,0x7f800001U};
 const WitnessClass expected[]={WitnessClass::positiveZero,WitnessClass::negativeZero,WitnessClass::subnormal,WitnessClass::subnormal,WitnessClass::subnormal,WitnessClass::subnormal,WitnessClass::normal,WitnessClass::normal,WitnessClass::normal,WitnessClass::normal,WitnessClass::normal,WitnessClass::infinity,WitnessClass::infinity,WitnessClass::nan,WitnessClass::nan,WitnessClass::nan};
 unsigned candidates=0, fallback=0; float bound=from(0x3f000000U);
 for(unsigned i=0;i<16;++i){float x=from(words[i]); check(witnessClass(x)==expected[i]); check(witnessBits(x)==words[i]); bool c=witnessInputCandidate(x,bound,p,p); bool want=before.known && (i==0||i==6||i==7||i==8||i==9);check(c==want); candidates+=c; fallback+=!c;}
 auto mismatch=p; mismatch.arithmetic=WitnessArithmetic::sdkDefault;
 check(!witnessInputCandidate(bound,bound,p,mismatch));
 auto wrongenv=p;wrongenv.environment.controls^=1;check(!witnessInputCandidate(bound,bound,p,wrongenv));
 auto unknown=p;unknown.environment.known=false;check(!witnessInputCandidate(bound,bound,p,unknown));
 for(auto w:{0U,0x80000000U,1U,0x80000001U,0x7fc00001U,0x7f800000U,0xbf000000U}) {float b=from(w);check(!witnessInputCandidate(bound,b,p,p));}
 // Observe actual arithmetic without changing FTZ/DAZ/FZ or rounding controls.
 volatile float sub=from(1), two=2, minimumNormal=from(0x00800000U), half=0.5f;
 float consumed=sub*two, produced=minimumNormal*half;
 check(sameWitnessEnvironment(before,witnessEnvironment()) || !before.known);
 std::printf("{\"checks\":%u,\"input_words\":16,\"candidates\":%u,\"fallbacks\":%u,\"arch\":%u,\"environment_known\":%s,\"controls\":%llu,\"subnormal_input_times_two_bits\":%u,\"minimum_normal_times_half_bits\":%u,\"environment_unchanged\":true}\n",checks,candidates,fallback,before.arch,before.known?"true":"false",(unsigned long long)before.controls,witnessBits(consumed),witnessBits(produced));
}
