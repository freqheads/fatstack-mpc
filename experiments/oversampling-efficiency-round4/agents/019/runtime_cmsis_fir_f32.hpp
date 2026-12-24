#pragma once
// Optional dependency: compile/link CMSIS-DSP's f32 FIR + decimator kernels
// and initialization functions with the SAME ARM_MATH_NEON definition as here.
#include "runtime_fir_f32.hpp"
#include <dsp/filtering_functions.h>
#include <cstring>

namespace dsp_lab { namespace runtime {
// Owns coefficient/state storage. API matches FirF32, including phase-0 stride.
// CMSIS expects reversed coefficients and accumulates in a different order;
// this backend does NOT promise bitwise equivalence to FirF32.
class CmsisFirF32 {
    std::vector<float> reversed_,state_;
    arm_fir_instance_f32 fir_{};
    arm_fir_decimate_instance_f32 decimator_{};
    std::size_t maximum_=0;
    unsigned stride_=1;
public:
    CmsisFirF32()=default;
    CmsisFirF32(const CmsisFirF32&)=delete;
    CmsisFirF32& operator=(const CmsisFirF32&)=delete;
    CmsisFirF32(CmsisFirF32&&)=default;
    CmsisFirF32& operator=(CmsisFirF32&&)=default;
    void configure(const std::vector<float>& coeffs,std::size_t maximum,unsigned stride=1) {
        const auto extent=fir32_detail::stateSize(coeffs.size(),maximum,stride);
        reversed_.assign(coeffs.rbegin(),coeffs.rend());reversed_.resize(coeffs.size()+4,0.f);state_.assign(extent+8,0.f);
        maximum_=maximum;stride_=stride;
        if(stride==1)arm_fir_init_f32(&fir_,uint16_t(coeffs.size()),reversed_.data(),state_.data(),uint32_t(maximum));
        else if(arm_fir_decimate_init_f32(&decimator_,uint16_t(coeffs.size()),uint8_t(stride),reversed_.data(),state_.data(),uint32_t(maximum))!=ARM_MATH_SUCCESS)
            throw std::invalid_argument("CMSIS decimator rejected dimensions");
    }
    void reserve(std::size_t maximum) {
        if(maximum<=maximum_)return;
        const auto extent=fir32_detail::stateSize(reversed_.size(),maximum,stride_);
        state_.resize(extent+8,0.f);maximum_=maximum;
        if(stride_==1)fir_.pState=state_.data();else decimator_.pState=state_.data();
    }
    bool copySignalStateFrom(const CmsisFirF32& other) noexcept {
        if(maximum_!=other.maximum_ || stride_!=other.stride_ || reversed_.size()!=other.reversed_.size() || std::memcmp(reversed_.data(),other.reversed_.data(),reversed_.size()*sizeof(float))!=0 || state_.size()!=other.state_.size())return false;
        std::copy(other.state_.begin(),other.state_.end(),state_.begin());return true;
    }
    // Experimental: compare and copy only the live delay prefix. Scratch tail
    // is overwritten by CMSIS before use on the qualified native kernels.
    std::size_t dirtyScannedWords=0,dirtyCopiedWords=0;
    bool copySignalHistoryDirtyFrom(const CmsisFirF32& other) noexcept {
        if(reversed_.empty() || maximum_!=other.maximum_ || stride_!=other.stride_ || reversed_.size()!=other.reversed_.size() || state_.size()!=other.state_.size() || std::memcmp(reversed_.data(),other.reversed_.data(),reversed_.size()*sizeof(float)))return false;
        const std::size_t live=reversed_.size()-5;
        for(std::size_t first=0;first<live;){
            ++dirtyScannedWords;
            if(std::memcmp(&state_[first],&other.state_[first],sizeof(float))==0){++first;continue;}
            std::size_t end=first+1;
            while(end<live){++dirtyScannedWords;if(std::memcmp(&state_[end],&other.state_[end],sizeof(float))==0)break;++end;}
            std::copy(other.state_.begin()+first,other.state_.begin()+end,state_.begin()+first);
            dirtyCopiedWords+=end-first;first=end;
        }
        return true;
    }
    void reset() noexcept {std::fill(state_.begin(),state_.end(),0.);}
    std::size_t storageBytes() const noexcept {return (reversed_.capacity()+state_.capacity())*sizeof(float);}
    bool process(const float* input,float* output,std::size_t count) noexcept {
        if(reversed_.empty() || count>maximum_ || count%stride_)return false;
        if(!count)return true;
        if(!input || !output)return false;
        if(stride_==1)arm_fir_f32(&fir_,input,output,uint32_t(count));
        else arm_fir_decimate_f32(&decimator_,input,output,uint32_t(count));
        return true;
    }
};
}} // namespace dsp_lab::runtime
