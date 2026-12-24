#include <dsp_lab/runtime_symmetric_fir.hpp>
#include <array>
#include <cassert>
#include <cmath>
int main(){
 using dsp_lab::runtime::SymmetricFirF32;
 SymmetricFirF32 a,b;a.configure({.125,.25,.25,.25,.125},16);b.configure({.125,.25,.25,.25,.125},16);
 std::array<double,16>x{},y{},z{};x[0]=1;x[7]=-.3;
 assert(a.process(x.data(),y.data(),16));
 for(int i=0;i<16;++i)assert(b.process(x.data()+i,z.data()+i,1));
 assert(y==z);assert(y[0]==.125);assert(y[2]==.25);
 a.reset();std::array<double,16> repeat{};assert(a.process(x.data(),repeat.data(),16));assert(y==repeat);
 assert(!a.process(x.data(),repeat.data(),17));
 bool rejected=false;try{a.configure({1.,2.},16);}catch(const std::invalid_argument&){rejected=true;}assert(rejected);
}
