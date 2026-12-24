#include "/private/tmp/fatstack-r3-balanced/src/GuardbandCoefficients.h"
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
static const dsp_lab::runtime::HermiteTanhBlock<512> law;
extern "C" int taps(int f,double*out){auto h=fatstackGuardband::taps(f);for(unsigned i=0;i<h.size();++i)out[i]=float(h[i]);return h.size();}
extern "C" void clip(float*v,int n,float k){law.softClip(v,n,k);}
