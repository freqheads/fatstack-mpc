from pathlib import Path
import shutil, hashlib, json, difflib
root=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-efficiency-round4/agents/039')
stage=Path('/private/tmp/fatstack-r4-039')
base=Path('/private/tmp/fatstack-r3-post-balanced')
shutil.copytree(base/'dsp-lab',stage/'dsp-lab',dirs_exist_ok=True)
inc=stage/'dsp-lab/src/dsp_lab/include/dsp_lab'
new='''#pragma once
#include <cstddef>
#include <cstring>
namespace dsp_lab { namespace runtime {
// Caller owns paired identical processing/state and must observe every FIR input.
class StereoEqualitySinceResetF32 {
    bool equal_=true;
public:
    void resetAfterPairedStateReset() noexcept { equal_=true; }
    void invalidate() noexcept { equal_=false; }
    bool valid() const noexcept { return equal_; }
    bool observe(float left,float right) noexcept {
        if(equal_ && std::memcmp(&left,&right,sizeof(float))!=0)equal_=false;
        return equal_;
    }
};
}}
'''
(inc/'runtime_stereo_equality_f32.hpp').write_text(new)
doc='''# StereoEqualitySinceResetF32 (private proposal)\n\nobserve(float,float) consumes one pair at the actual Float32 FIR boundary. Comparison is object-bit equality, including signed zero and NaN payloads. valid() latches false on divergence and never rejoins merely because recent samples match. Observe all warm/replay inputs. Identical processing, coefficients, controls, arithmetic and paired initial state are caller preconditions. Every shared render must copy ALL FIR signal states, not only output. ResetAfterPairedStateReset is permitted only after both actual channel states are reset identically; invalidate handles failed compatibility copies. No allocation, exceptions, ownership transfer or added latency. Nonfinite audio processing is outside this proposal's qualification.\n\nExample: reset both FIRs; resetAfterPairedStateReset(); observe each input pair; process left; if valid(), copy the left FIR state to right and output; otherwise process right. Resetting the token alone while states diverge is a caller contract violation.\n'''
(stage/'dsp-lab/docs/STEREO_EQUALITY_F32.md').write_text(doc)
original=(base/'src/LimiterIsland.h').read_text()
s=original.split('    dsp_lab::runtime::MonotonicWindow<double,81> peakWindow;')[0]+'};\n'
s=s.replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
s=s.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_stereo_equality_f32.hpp>')
s=s.replace('bool equalSinceReset=true;','dsp_lab::runtime::StereoEqualitySinceResetF32 equality;')
s=s.replace('equalSinceReset=true;sharedFrames=0;','equality.resetAfterPairedStateReset();sharedFrames=0;')
s=s.replace('if(equalSinceReset)for(int n=0;n<count;++n)', 'if(equality.valid())for(int n=0;n<count;++n)')
s=s.replace('if(std::memcmp(&l,&r,sizeof(float))!=0){equalSinceReset=false;break;}','if(!equality.observe(l,r))break;')
s=s.replace('c==1 && equalSinceReset','c==1 && equality.valid()').replace('equalSinceReset=false;','equality.invalidate();')
(stage/'PathProbe.hpp').write_text(s)
shutil.copy(base/'src/GuardbandCoefficients.h',stage/'GuardbandCoefficients.h')
(root/'private-dsp-lab/src/dsp_lab/include/dsp_lab').mkdir(parents=True,exist_ok=True)
(root/'private-dsp-lab/src/dsp_lab/include/dsp_lab/runtime_stereo_equality_f32.hpp').write_text(new)
(root/'private-dsp-lab/docs').mkdir(exist_ok=True)
(root/'private-dsp-lab/docs/STEREO_EQUALITY_F32.md').write_text(doc)
patch=''.join(difflib.unified_diff([],new.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_stereo_equality_f32.hpp'))+''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/STEREO_EQUALITY_F32.md'))
(root/'dsp-lab.patch').write_text(patch)
(root/'PathProbe.hpp').write_text(s)
(root/'GuardbandCoefficients.h').write_bytes((stage/'GuardbandCoefficients.h').read_bytes())
(root/'source-lock.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [base/'src/LimiterIsland.h',base/'src/GuardbandCoefficients.h',inc/'runtime_cmsis_fir_f32.hpp',inc/'runtime_fir_f32.hpp',inc/'runtime_stereo_equality_f32.hpp',stage/'PathProbe.hpp']},indent=2))
