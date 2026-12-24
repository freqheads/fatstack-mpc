#pragma once
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
namespace dsp_lab::runtime {
// Immutable source block classification; no detector state or queue ownership.
template<std::size_t Capacity> class FiniteTripletMask {
 std::array<std::uint8_t,Capacity> bits{}; std::size_t count_=0; std::uint64_t token_=0;
 public:
 bool classify(const double* l,const double* r,const float* k,std::size_t n,std::uint64_t token){
  if(n>Capacity || (n && (!l||!r||!k)))return false;
  for(std::size_t i=0;i<n;++i)bits[i]=std::uint8_t((std::isfinite(l[i])?1:0)|(std::isfinite(r[i])?2:0)|(std::isfinite(k[i])?4:0));
  count_=n;token_=token;return true;
 }
 bool lookup(std::size_t i,std::uint64_t token,bool& finite)const{
  if(i>=count_||token!=token_)return false;
  finite=bits[i]==7;return true;
 }
 void reset(){count_=0;}
};
}
