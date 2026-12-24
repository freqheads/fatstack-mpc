#pragma once
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Allocation-free frame clock. The caller advances once AFTER all channels.
class LinearCrossfadeClock {
public:
    struct State { std::uint32_t duration, remaining; };
    explicit LinearCrossfadeClock(std::uint32_t duration=512) noexcept
        : duration_(duration ? duration : 512) {}
    bool begin() noexcept { if (remaining_) return false; remaining_=duration_; return true; }
    void reset() noexcept { remaining_=0; }
    bool active() const noexcept { return remaining_!=0; }
    std::uint32_t remaining() const noexcept { return remaining_; }
    double weight() const noexcept { return remaining_ ? 1-double(remaining_)/duration_ : 1; }
    template<class T> T mix(T previous,T current) const noexcept {
        const double fade=remaining_ ? 1-double(remaining_)/duration_ : 1;
        return remaining_ ? T(previous*(1-fade)+current*fade) : current;
    }
    void advanceFrame() noexcept { if (remaining_) --remaining_; }
    State state() const noexcept { return {duration_,remaining_}; }
    bool restore(State state) noexcept {
        if (state.duration!=duration_ || state.remaining>duration_) return false;
        remaining_=state.remaining; return true;
    }
private:
    std::uint32_t duration_,remaining_=0;
};
}} // namespace dsp_lab::runtime
