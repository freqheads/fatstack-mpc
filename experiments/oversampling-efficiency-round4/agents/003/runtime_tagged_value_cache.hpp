#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Private proposal: caller key identifies immutable source value until reset.
template<class T, std::size_t Capacity> class TaggedValueCache {
    static_assert(Capacity>0,"positive capacity");
    struct Entry { std::uint64_t key=0; bool valid=false; T value{}; };
    std::array<Entry,Capacity> entries_{};
public:
    void reset() noexcept { for(auto& e:entries_)e.valid=false; }
    template<class Compute> T getOrCompute(std::uint64_t key,Compute&& compute) {
        auto& e=entries_[key%Capacity];
        if(!e.valid||e.key!=key){T next=compute();e.value=next;e.key=key;e.valid=true;}
        return e.value;
    }
};
}}
