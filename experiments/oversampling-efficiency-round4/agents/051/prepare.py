from pathlib import Path
import difflib,json,hashlib,shutil
p=Path('/private/tmp/fatstack-r4-051'); a=Path('experiments/oversampling-efficiency-round4/agents/051'); inc=p/'dsp-lab/src/dsp_lab/include/dsp_lab'
baseline=Path('/private/tmp/fatstack-r3-post-balanced')
p.mkdir(parents=True,exist_ok=True)
shutil.copytree(baseline/'dsp-lab',p/'dsp-lab',dirs_exist_ok=True)
shutil.copy2(baseline/'src/LimiterIsland.h',p/'LimiterIsland-baseline.h')
shutil.copy2(baseline/'src/GuardbandCoefficients.h',p/'GuardbandCoefficients.h')
patch=''
for name in ['runtime_cmsis_fir_f32.hpp','runtime_fir_f32.hpp']:
 f=inc/name; old=f.read_text(); new=old
 if name.startswith('runtime_cmsis'):
  new=new.replace('class CmsisFirF32 {','class CmsisFirF32 {\n#ifdef DSP_LAB_FIR_TRANSPORT_TEST_ACCESS\n    friend struct FirTransportTestAccess;\n#endif')
  start=new.index('    bool copySignalStateFrom('); end=new.index('    void reset()',start)
  new=new[:start]+'''    bool canCopySignalStateFrom(const CmsisFirF32& other) const noexcept {
        return !reversed_.empty() && maximum_==other.maximum_ && stride_==other.stride_ && reversed_.size()==other.reversed_.size() && state_.size()==other.state_.size() && std::memcmp(reversed_.data(),other.reversed_.data(),reversed_.size()*sizeof(float))==0;
    }
    bool copySignalStateFrom(const CmsisFirF32& other) noexcept {
        if(!canCopySignalStateFrom(other))return false;
        std::copy(other.state_.begin(),other.state_.end(),state_.begin());return true;
    }
'''+new[end:]
 else:
  new=new.replace('template<class Kernel> class PolyphaseFirF32 {','template<class Kernel> class PolyphaseFirF32 {\n#ifdef DSP_LAB_FIR_TRANSPORT_TEST_ACCESS\n    friend struct FirTransportTestAccess;\n#endif')
  # Only additive preflight, preserving generic Kernel interface compatibility.
  needle='    bool copySignalStateFrom(const PolyphaseFirF32& other) noexcept {'
  new=new.replace(needle,'''    // Optional preflight requires Kernel::canCopySignalStateFrom; no mutation.
    bool canCopySignalStateFrom(const PolyphaseFirF32& other) const noexcept {
        if(phases_.empty() || maximum_!=other.maximum_ || phases_.size()!=other.phases_.size())return false;
        for(std::size_t i=0;i<phases_.size();++i)
            if(!phases_[i].canCopySignalStateFrom(other.phases_[i]))return false;
        return true;
    }
'''+needle)
 f.write_text(new); (a/('baseline-'+name)).write_text(old); (a/name).write_text(new)
 patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+name,tofile='b/src/dsp_lab/include/dsp_lab/'+name))
(a/'dsp-lab.patch').write_text(patch)
# Expose the actual plugin Path for this standalone test, without changing its expressions.
s=(p/'LimiterIsland-baseline.h').read_text().replace('class FatstackLimiterIsland {','struct FatstackLimiterIsland {');s=s[:s.index('    dsp_lab::runtime::MonotonicWindow<double,81> peakWindow;')]+'};\n';(p/'LimiterIsland-probe.h').write_text(s)
doc=p/'dsp-lab/docs/proposals/cross-factor-history.md'
doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text((a/'CONTRACT.md').read_text())
patch+=''.join(difflib.unified_diff([],doc.read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/proposals/cross-factor-history.md'))
(a/'dsp-lab.patch').write_text(patch)
