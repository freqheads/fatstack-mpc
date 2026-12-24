#pragma once
#include <cstddef>
namespace dsp_lab::runtime {
// Generic chronological consecutive-eligibility counter. No audio processing.
class CausalEligibilityHold {
 std::size_t required_, safe_=0;
public:
 explicit CausalEligibilityHold(std::size_t required):required_(required){}
 void reset() noexcept {safe_=0;}
 bool push(bool eligible) noexcept {if(!eligible){safe_=0;return false;} if(safe_<required_)++safe_;return safe_>=required_;}
 std::size_t count()const noexcept{return safe_;}
};
}
