#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab::runtime {
// Explicit index transport only. Caller owns timeline validity and flag meanings.
template<class Signal,class Value,class Control,class Gain,std::size_t Channels,std::size_t N>
class SplitHistory {
    static_assert(N && !(N&(N-1)),"capacity must be a power of two");
public:
    struct Record {std::array<Signal,Channels> signal{};std::array<Value,Channels> value{};Control control{};Gain gain{};std::uint8_t flags=0;};
    void reset(const Record& initial) noexcept {for(std::size_t i=0;i<N;++i)store(i,initial);}
    void store(std::uint64_t t,const Record& r) noexcept {const auto i=index(t);for(std::size_t c=0;c<Channels;++c){signals_[c][i]=r.signal[c];values_[c][i]=r.value[c];}controls_[i]=r.control;gains_[i]=r.gain;flags_[i]=r.flags;}
    const Signal& signal(std::uint64_t t,std::size_t channel)const noexcept{return signals_[channel][index(t)];}
    const Value& value(std::uint64_t t,std::size_t channel)const noexcept{return values_[channel][index(t)];}
    const Control& control(std::uint64_t t)const noexcept{return controls_[index(t)];}
    const Gain& gain(std::uint64_t t)const noexcept{return gains_[index(t)];}
    std::uint8_t flags(std::uint64_t t)const noexcept{return flags_[index(t)];}
    Record load(std::uint64_t t)const noexcept {Record r;for(std::size_t c=0;c<Channels;++c){r.signal[c]=signal(t,c);r.value[c]=value(t,c);}r.control=control(t);r.gain=gain(t);r.flags=flags(t);return r;}
private:
    static std::size_t index(std::uint64_t t)noexcept{return std::size_t(t)&(N-1);}
    std::array<std::array<Signal,N>,Channels> signals_{};
    std::array<Control,N> controls_{};
    std::array<std::array<Value,N>,Channels> values_{};
    std::array<Gain,N> gains_{};
    std::array<std::uint8_t,N> flags_{};
};
}
