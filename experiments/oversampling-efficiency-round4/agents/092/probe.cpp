#include <dsp_lab/runtime_exact_word_audit.hpp>
#include <dsp_lab/runtime_tanh_lut.hpp>
#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include <cstdio>
#include <limits>
using namespace dsp_lab::runtime;
unsigned word(float x){unsigned u;std::memcpy(&u,&x,4);return u;}
int main(){float nz=-0.f,pz=0.f,nan=std::numeric_limits<float>::quiet_NaN();CubicTanhLut<> lut;VariationWindow<2,81> v;
auto bad=v.push({double(nan),0});int invalid=0;for(int i=0;i<81;++i)invalid+=!v.push({0,0}).finite;
float a=softClipWithTanh(nan,.9f,lut),b=softClipWithTanh(-nan,.9f,lut);
volatile double dz=-0.;float cast=float(dz);
std::printf("{\"cast_negative_zero_word\":%u,\"finite_saturate_negative_zero_word\":%u,\"nan_clip_word\":%u,\"negative_nan_clip_word\":%u,\"lut_negative_zero_word\":%u,\"strict_zero_equal\":%s,\"normalized_zero_equal\":%s,\"nan_oddness_exact\":%s,\"variation_nonfinite_accepted\":%s,\"subsequent_invalid_frames\":%d}\n",word(cast),word(finiteSaturate(nz)),word(a),word(b),word(lut(nz)),exactFloatWord(nz,pz)?"true":"false",(nz==pz)?"true":"false",exactFloatWord(-a,b)?"true":"false",bad.finite?"true":"false",invalid);
return exactFloatWord(nz,pz)||!(nz==pz)||word(a)!=0||word(b)!=0||bad.finite||invalid!=80;
}
