#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/float_boundary_probe.hpp>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <iomanip>
#include <limits>
using dsp_lab::validation::bits;
using dsp_lab::validation::value;
using dsp_lab::validation::firstTrue;
int main(){
 std::cout<<std::setprecision(12)<<"{\"platform\":\"native AppleARM64 macOS\",\"cases\":[";
 float knees[]={0.f,.1f,.25f,.5f,.9f,.99f,std::nextafter(1.f,0.f)};
 unsigned totalFail=0;bool comma=false;
 for(float k:knees){auto pred=[&](float x){return dsp_lab::runtime::softClip(x,k)==1.f;}; auto b=firstTrue(bits(k),bits(std::numeric_limits<float>::max()),pred);unsigned fail=0;std::uint64_t tests=0;
 // Exhaustively retain a substantial upper interval, then cover every exponent
 // and low mantissa samples. This is not a proof for all finite Floats.
 auto stop=bits(32.f);
 for(auto u=b;u<=stop;++u){float x=value(u);fail+=!pred(x);fail+=dsp_lab::runtime::softClip(-x,k)!=-1.f;tests+=2;}
 std::uint32_t seed=7;for(int i=0;i<200000;++i){seed=seed*1664525u+1013904223u;auto u=b+seed%(0x7f800000u-b);float x=value(u);fail+=!pred(x);tests++;}
 totalFail+=fail;if(comma)std::cout<<",";comma=true;std::cout<<"{\"knee\":"<<k<<",\"first_input_one\":"<<value(b)<<",\"first_bits\":"<<b<<",\"predecessor_output\":"<<dsp_lab::runtime::softClip(value(b-1),k)<<",\"checked_endpoint_words\":"<<tests<<",\"failures\":"<<fail<<"}";
 }
 auto t=firstTrue(bits(0.f),bits(32.f),[](float x){return std::tanh(x)==1.f;});
 std::uint64_t primitiveTests=0,primitiveFailures=0;for(std::uint32_t u=t;u<0x7f800000u;++u){float x=value(u);primitiveFailures+=std::tanh(x)!=1.f;primitiveFailures+=std::tanh(-x)!=-1.f;primitiveTests+=2;}
 std::cout<<"],\"primitive_exhaustive_words\":"<<primitiveTests<<",\"primitive_exhaustive_failures\":"<<primitiveFailures<<",\"tanh_first_one\":"<<value(t)<<",\"tanh_first_bits\":"<<t<<",\"tanh_previous\":"<<std::tanh(value(t-1))<<",\"failures\":"<<totalFail<<"}\n";
 return totalFail?1:0;
}
