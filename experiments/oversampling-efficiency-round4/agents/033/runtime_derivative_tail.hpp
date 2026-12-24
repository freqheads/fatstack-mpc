#pragma once
#include <array>
#include <cmath>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <vector>
namespace dsp_lab::runtime {
// Absolute FIR derivative envelope, including an explicit older-support tail.
template<std::size_t Capacity> class DerivativeTailEnvelope {
 std::array<double,Capacity> weights{},differences{}; std::size_t size_=0,cursor=0; bool poisoned=false;
 public:
 struct Bound { double recent,tail; bool valid; double total()const{return recent+tail;} };
 void configure(const std::vector<double>& coefficients){
  if(coefficients.empty()||coefficients.size()>Capacity)throw std::invalid_argument("coefficient capacity");
  for(double x:coefficients)if(!std::isfinite(x))throw std::invalid_argument("finite coefficients required");
  size_=coefficients.size();for(std::size_t k=0;k<size_;++k)weights[k]=std::abs(coefficients[k]);reset();
 }
 void reset(){differences.fill(0);cursor=0;poisoned=false;}
 Bound push(double difference,std::size_t recentFrames){
  if(!size_||recentFrames>size_)throw std::invalid_argument("unconfigured or invalid recent support");
  if(!std::isfinite(difference))poisoned=true;
  if(poisoned)return {std::numeric_limits<double>::infinity(),0,false};
  differences[cursor]=std::abs(difference);double recent=0,tail=0;
  for(std::size_t k=0;k<size_;++k){double term=weights[k]*differences[(cursor+size_-k)%size_];if(k<recentFrames)recent+=term;else tail+=term;}
  cursor=(cursor+1)%size_;return {recent,tail,true};
 }
 std::size_t support()const{return size_;}
};
}
