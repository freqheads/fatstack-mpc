#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
struct RingSpan { std::size_t offset=0, count=0; };
// Physical chronological ring view. No ownership, allocation, sample arithmetic or state.
// Capacity must be power-of-two so uint64 wrap has the same original mask semantics.
template<std::size_t Capacity>
bool ringSpans(std::uint64_t start, std::size_t count, std::array<RingSpan,2>& spans) noexcept {
    static_assert(Capacity>0 && (Capacity&(Capacity-1))==0,"power-of-two ring required");
    if(count>Capacity)return false; // Leave caller state untouched on rejection.
    std::array<RingSpan,2> next{};
    if(count){const auto offset=std::size_t(start & (Capacity-1));
        const auto first=count<Capacity-offset?count:Capacity-offset;
        next[0]={offset,first};next[1]={0,count-first};}
    spans=next;return true;
}
}}
