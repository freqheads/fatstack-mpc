// SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_smoothing.hpp>
#include <cstring>
#include <type_traits>
namespace dsp_lab::runtime {
// Caller retains cadence, state, elapsed coefficient generation and FP environment.
// This caches only a bitwise fixed point of smooth, never an approximate one.
template<class T, SmoothingForm Form, Settle Finish>
class SettledSmoothingDispatch {
    static_assert(std::is_same_v<T,float> || std::is_same_v<T,double>);
    bool valid_ = false;
    T state_{}, target_{}, coefficient_{}, tolerance_{};
    static bool same(T a, T b) noexcept { return std::memcmp(&a,&b,sizeof(T)) == 0; }
public:
    void invalidate() noexcept { valid_ = false; }
    T step(T state, T target, T coefficient, T tolerance=T(0), bool* reused=nullptr) noexcept {
        const bool hit = valid_ && same(state,state_) && same(target,target_) &&
            same(coefficient,coefficient_) && same(tolerance,tolerance_);
        if(reused) *reused=hit;
        if(hit) return state_;
        const T next=smooth<T,Form,Finish>(state,target,coefficient,tolerance);
        valid_=std::isfinite(state) && std::isfinite(target) && std::isfinite(coefficient)
            && std::isfinite(tolerance) && same(state,next);
        if(valid_) {state_=state;target_=target;coefficient_=coefficient;tolerance_=tolerance;}
        return next;
    }
};
}
