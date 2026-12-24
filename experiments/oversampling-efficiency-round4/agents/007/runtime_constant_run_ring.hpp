#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cmath>
namespace dsp_lab { namespace runtime {
// Append-only chronological constant-range certificate. No audio arithmetic changes.
template<class T, std::size_t Capacity> class ConstantRunRing {
    static_assert(Capacity > 0, "nonempty ring required");
    struct Entry { T value{}; std::uint64_t tag=0, run=0; bool valid=false; };
    std::array<Entry,Capacity> entries_{};
    std::uint64_t next_=0, run_=0;
    T previous_{};
    bool have_=false;
public:
    void reset() { for(auto& e:entries_)e.valid=false; next_=run_=0; have_=false; }
    void append(T value) {
        if(!have_ || !(value==previous_))run_=next_;
        entries_[next_%Capacity]={value,next_,run_,true};
        previous_=value;have_=true;++next_;
    }
    // Inclusive endpoints; invalid requests fail closed, without reading a range.
    bool positiveFiniteConstant(std::uint64_t first,std::uint64_t last,T& value) const {
        if(first>last || last-first>=Capacity || last>=next_)return false;
        const auto& a=entries_[first%Capacity];const auto& b=entries_[last%Capacity];
        if(!a.valid||!b.valid||a.tag!=first||b.tag!=last)return false;
        if(!(a.value>T(0))||!std::isfinite(a.value)||b.run>first)return false;
        value=a.value;return true;
    }
};
}}
