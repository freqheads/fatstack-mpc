#pragma once
#include <array>
#include <vector>
#include <cstddef>
#include <limits>
#include <stdexcept>
namespace dsp_lab { namespace runtime {
// Scratch ownership only: processing caller MUST overwrite the full active prefix.
template<std::size_t Channels> class PreparedFirScratch {
    std::array<std::vector<float>,Channels> input_,high_;
    std::size_t maximum_=0,expansion_=0;
public:
    void prepare(std::size_t maximum,std::size_t expansion) {
        if(!maximum||!expansion||maximum>std::numeric_limits<std::size_t>::max()/expansion/sizeof(float))
            throw std::invalid_argument("invalid scratch dimensions");
        for(std::size_t c=0;c<Channels;++c){input_[c].resize(maximum);high_[c].resize(maximum*expansion);}
        maximum_=maximum;expansion_=expansion;
    }
    bool accepts(std::size_t count,std::size_t expansion) const noexcept {
        return maximum_ && count<=maximum_ && expansion==expansion_;
    }
    float* input(std::size_t channel) noexcept {return input_[channel].data();}
    float* high(std::size_t channel) noexcept {return high_[channel].data();}
    std::size_t storageBytes() const noexcept {
        std::size_t n=0;for(std::size_t c=0;c<Channels;++c)n+=(input_[c].capacity()+high_[c].capacity())*sizeof(float);return n;
    }
};
}}
