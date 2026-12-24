#pragma once
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Persistent power-of-two ring cursor. Never owns or reads sample storage.
template<std::size_t Capacity> class RingCountdown {
    static_assert(Capacity && !(Capacity & (Capacity-1)), "power-of-two capacity required");
    static_assert(Capacity <= UINT64_MAX, "capacity must fit uint64_t");
    std::size_t index_=0, left_=Capacity;
public:
    void reset(std::uint64_t absolute=0) noexcept {
        index_=std::size_t(absolute & std::uint64_t(Capacity-1)); left_=Capacity-index_;
    }
    std::size_t index() const noexcept { return index_; }
    std::size_t untilWrap() const noexcept { return left_; }
    // Consume a contiguous run, including its final slot. Reject oversized runs
    // without mutation; count=0 succeeds without an event. wrapped is always set.
    bool advance(std::size_t count, bool& wrapped) noexcept {
        wrapped=false;
        if(count>left_) return false;
        index_+=count;left_-=count;
        if(!left_) {index_=0;left_=Capacity;wrapped=true;}
        return true;
    }
};
}}
