#pragma once
#include "runtime_fir_f32.hpp"
#include <array>
namespace dsp_lab { namespace runtime {
// Independent channel state; phase-major scheduling with one stereo source visit.
template<class Kernel> class StereoPhaseF32 {
    std::array<std::vector<Kernel>,2> kernels_;
    std::array<std::vector<float>,2> packed_;
    std::vector<float> scratch_;
    std::size_t maximum_=0;
    unsigned factor_=0;
public:
    void configure(const std::vector<float>& coefficients,unsigned factor,std::size_t maximum) {
        if(!factor||factor>255||coefficients.size()<factor||!maximum||maximum>UINT32_MAX/factor)
            throw std::invalid_argument("Invalid stereo polyphase dimensions");
        fir32_detail::stateSize(coefficients.size(),maximum*factor,factor);
        factor_=factor;maximum_=maximum;scratch_.assign(maximum,0.f);
        for(unsigned c=0;c<2;++c){
            kernels_[c]=std::vector<Kernel>(factor);packed_[c].assign(maximum,0.f);
            for(unsigned p=0;p<factor;++p){std::vector<float> taps;
                for(std::size_t k=p;k<coefficients.size();k+=factor)taps.push_back(coefficients[k]);
                kernels_[c][p].configure(taps,maximum);
            }
        }
    }
    void reset() noexcept {for(auto& bank:kernels_)for(auto& k:bank)k.reset();}
    // Reader(n) yields an indexable stereo pair. Called exactly count times.
    // No allocation; outputs must be distinct, valid for count*factor floats.
    template<class Reader> bool process(Reader read,float* left,float* right,std::size_t count) {
        if(!factor_||count>maximum_||(!left&&count)||(!right&&count)||left==right)return false;
        for(std::size_t n=0;n<count;++n){const auto x=read(n);packed_[0][n]=float(x[0]);packed_[1][n]=float(x[1]);}
        std::array<float*,2> out{left,right};
        for(unsigned p=0;p<factor_;++p)for(unsigned c=0;c<2;++c){
            if(!kernels_[c][p].process(packed_[c].data(),scratch_.data(),count))return false;
            for(std::size_t n=0;n<count;++n)out[c][n*factor_+p]=scratch_[n];
        }
        return true;
    }
};
}}
