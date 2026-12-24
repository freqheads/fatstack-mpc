#include <dsp_lab/runtime_neon_bounded_symmetric_fir.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include <cassert>
#include <iostream>
#include <iomanip>
#include <cstring>
using K=dsp_lab::runtime::NeonBoundedSymmetricFirF32;
int main(){K a,b,empty;assert(!empty.copySignalStateFrom(empty));std::vector<float> taps{.1f,.2f,.4f,.2f,.1f};a.configure(taps,16,2,2);b.configure(taps,16,2,2);float x[16],y[8],z[8];unsigned blocks=0;
for(int j=0;j<100;++j){for(int i=0;i<16;++i)x[i]=std::sin(float(i+j));assert(a.process(x,y,16));assert(b.processAssumingBounded(x,z,16));assert(!std::memcmp(y,z,sizeof y));++blocks;}
x[15]=std::numeric_limits<float>::max();assert(a.process(x,y,16));assert(b.process(x,z,16));assert(!b.historyIsCertifiedBounded());for(auto&v:x)v=.2f;assert(a.process(x,y,2));assert(b.processAssumingBounded(x,z,2));assert(!std::memcmp(y,z,sizeof(float)));assert(!b.historyIsCertifiedBounded());assert(a.process(x,y,16));assert(b.processAssumingBounded(x,z,16));assert(!std::memcmp(y,z,sizeof y));assert(b.historyIsCertifiedBounded());
x[15]=std::numeric_limits<float>::quiet_NaN();a.process(x,y,16);b.process(x,z,16);assert(!b.historyIsCertifiedBounded());K c;c.configure(taps,16,2,2);assert(c.copySignalStateFrom(b));assert(!c.historyIsCertifiedBounded());b.reset();assert(b.historyIsCertifiedBounded());assert(!b.processAssumingBounded(x,z,17));assert(b.processAssumingBounded(nullptr,nullptr,0));
dsp_lab::runtime::HermiteTanhBlock<513> unproved;assert(std::isinf(unproved.softClipMagnitudeBound()));dsp_lab::runtime::HermiteTanhBlock<512> h;assert(h.softClipMagnitudeBound()<2);unsigned samples=0;for(float knee:{-1.f,0.f,.9f,1.f,2.f,std::numeric_limits<float>::quiet_NaN()}){float v[16]={0,-0.f,1,-1,10,-10,1e30f,-1e30f,std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN(),.5f,-.5f,.91f,-.91f,.1f};h.softClip(v,16,knee);for(float s:v){assert(std::isfinite(s)&&std::abs(s)<2);++samples;}}
std::cout<<std::setprecision(17)<<"{\"exact_blocks\":"<<blocks<<",\"sanitization_samples\":"<<samples<<",\"table_horner_bound\":"<<h.coefficientRoundoffBound()<<",\"postclip_bound\":"<<h.softClipMagnitudeBound()<<",\"negative_history_contracts\":true}";}
