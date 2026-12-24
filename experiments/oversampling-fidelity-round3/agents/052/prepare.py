from pathlib import Path
import shutil,difflib
w=Path('/private/tmp/fatstack-r3-052'); b=Path('/private/tmp/fatstack-r3-051/dsp-lab')
shutil.copytree(b,w/'dsp-lab',dirs_exist_ok=True)
i=w/'dsp-lab/src/dsp_lab/include/dsp_lab'
p=i/'runtime_cmsis_fir_f32.hpp';s=p.read_text().replace('#include <cstring>','#include <cstring>\n#include <cmath>')
s=s.replace('    unsigned stride_=1;','    unsigned stride_=1;\n    std::size_t zeroSuffix_=0;\n    bool coefficientsFinite_=false;')
s=s.replace('        maximum_=maximum;stride_=stride;','        maximum_=maximum;stride_=stride;zeroSuffix_=coeffs.size()-1;\n        coefficientsFinite_=std::all_of(coeffs.begin(),coeffs.end(),[](float x){return std::isfinite(x);});')
a=s.index('    bool copySignalStateFrom');z=s.index('    std::size_t storageBytes()',a)
s=s[:a]+'''    bool canCopySignalStateFrom(const CmsisFirF32& other) const noexcept {
        return !reversed_.empty() && maximum_==other.maximum_ && stride_==other.stride_ &&
            reversed_.size()==other.reversed_.size() && state_.size()==other.state_.size() &&
            std::memcmp(reversed_.data(),other.reversed_.data(),reversed_.size()*sizeof(float))==0;
    }
    bool copySignalStateFrom(const CmsisFirF32& other) noexcept {
        if(!canCopySignalStateFrom(other))return false;
        std::copy(other.state_.begin(),other.state_.end(),state_.begin());
        zeroSuffix_=other.zeroSuffix_;return true;
    }
    static inline unsigned long long physicalInputs=0,physicalOutputs=0,imports=0;
    std::size_t signalHistorySize() const noexcept {return reversed_.empty()?0:reversed_.size()-5;}
    bool zeroHistoryKnown() const noexcept {return !reversed_.empty() && zeroSuffix_==signalHistorySize();}
    bool finiteCoefficients() const noexcept {return coefficientsFinite_;}
    // Exact-length history: chronological oldest first; no implicit epoch padding.
    bool projectSignalHistory(const float* chronological,std::size_t count) noexcept {
        if(reversed_.empty() || count!=signalHistorySize() || (!chronological && count))return false;
        return primeHistory(chronological,count);
    }
    // Bounded suffix import: discard older samples and left-pad missing samples +0.
    bool primeHistory(const float* chronological,std::size_t count) noexcept {
        if(reversed_.empty() || (!chronological && count))return false;
        const auto needed=signalHistorySize(), copied=std::min(needed,count);
        const float* suffix=copied?chronological+count-copied:nullptr;
        std::fill(state_.begin(),state_.end(),0.f);
        if(copied)std::copy_n(suffix,copied,state_.data()+needed-copied);
        zeroSuffix_=needed;
        for(std::size_t j=0;j<copied;++j) {
            if(suffix[j]==0.f)zeroSuffix_=std::min(needed,zeroSuffix_+1);
            else zeroSuffix_=0;
        }
        imports+=copied;return true;
    }
    void reset() noexcept {std::fill(state_.begin(),state_.end(),0.f);zeroSuffix_=signalHistorySize();}
''' +s[z:]
s=s.replace('        physicalInputs+=count;', '''        for(std::size_t j=0;j<count;++j) {
            if(input[j]==0.f)zeroSuffix_=std::min(signalHistorySize(),zeroSuffix_+1);
            else zeroSuffix_=0;
        }
        physicalInputs+=count;''')
p.write_text(s)
p=i/'runtime_fir_f32.hpp';s=p.read_text();a=s.index('    bool copySignalStateFrom',s.index('template<class Kernel>'));z=s.index('    void reset()',a)
s=s[:a]+'''    bool copySignalStateFrom(const PolyphaseFirF32& other) noexcept {
        if(phases_.empty() || maximum_!=other.maximum_ || phases_.size()!=other.phases_.size())return false;
        for(std::size_t i=0;i<phases_.size();++i)if(!phases_[i].canCopySignalStateFrom(other.phases_[i]))return false;
        for(std::size_t i=0;i<phases_.size();++i)phases_[i].copySignalStateFrom(other.phases_[i]);
        return true;
    }
    bool projectSignalHistory(const float* chronological,std::size_t count) noexcept {
        if(phases_.empty() || (!chronological && count))return false;
        for(const auto& phase:phases_)if(phase.signalHistorySize()>count)return false;
        for(auto& phase:phases_) {
            auto needed=phase.signalHistorySize();
            phase.projectSignalHistory(needed?chronological+count-needed:nullptr,needed);
        }
        return true;
    }
    bool primeHistory(const float* chronological,std::size_t count) noexcept {
        if(phases_.empty() || (!chronological && count))return false;
        for(auto& phase:phases_)phase.primeHistory(chronological,count);
        return true;
    }
''' +s[z:]
# preserve general Kernel copy compatibility by adding preflight to scalar backend too
pos=s.index('    bool copySignalStateFrom(const FirF32&')
s=s[:pos]+'''    bool canCopySignalStateFrom(const FirF32& other) const noexcept {
        return !coeffs_.empty() && maximum_==other.maximum_ && stride_==other.stride_ &&
            coeffs_.size()==other.coeffs_.size() && state_.size()==other.state_.size() &&
            std::memcmp(coeffs_.data(),other.coeffs_.data(),coeffs_.size()*sizeof(float))==0;
    }
''' +s[pos:]
p.write_text(s)
# save patch against canonical balanced baseline, not 051 partial patch
base=Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include/dsp_lab')
patch=''
for n in ['runtime_cmsis_fir_f32.hpp','runtime_fir_f32.hpp']:
 patch+=''.join(difflib.unified_diff((base/n).read_text().splitlines(True),(i/n).read_text().splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+n,tofile='b/src/dsp_lab/include/dsp_lab/'+n))
(w/'shared.patch').write_text(patch)
for n in ['probe.cpp','Island.h','GuardbandCoefficients.h']:
 shutil.copy(Path('/private/tmp/fatstack-r3-051')/n,w/n)
