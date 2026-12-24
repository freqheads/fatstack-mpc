#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>
namespace dsp_lab { namespace runtime {
// Private proposal: owned logical history; stale reads return the supplied reset value.
template<class T,std::size_t Capacity,class Epoch=std::uint64_t>
class EpochHistory {
    static_assert(Capacity>0,"nonzero history capacity");
    static_assert(std::is_unsigned<Epoch>::value,"unsigned epoch required");
    std::array<T,Capacity> values_{};
    std::array<Epoch,Capacity> tags_{};
    T resetValue_{};
    Epoch epoch_=1;
    std::uint64_t resetCount_=0,tagClears_=0;
public:
    explicit EpochHistory(T resetValue=T{}):resetValue_(resetValue){}
    void reset() noexcept {
        ++resetCount_;
        if(epoch_==std::numeric_limits<Epoch>::max()) {
            tags_.fill(Epoch(0));tagClears_+=Capacity;epoch_=1;
        } else ++epoch_;
    }
    void write(std::uint64_t position,const T& value) noexcept {
        const auto slot=std::size_t(position%Capacity);
        values_[slot]=value;tags_[slot]=epoch_;
    }
    T read(std::uint64_t position)const noexcept {
        const auto slot=std::size_t(position%Capacity);
        return tags_[slot]==epoch_?values_[slot]:resetValue_;
    }
    std::uint64_t resets()const noexcept{return resetCount_;}
    std::uint64_t tagClears()const noexcept{return tagClears_;}
};
}}
