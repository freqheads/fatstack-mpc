from pathlib import Path
import difflib,json,hashlib
root=Path('/private/tmp/fatstack-r4-057'); out=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-efficiency-round4/agents/057')
patch=[]
for name,typ in [('runtime_cmsis_fir_f32.hpp','float'),('runtime_cmsis_fir.hpp','double')]:
 p=root/'dsp-lab/src/dsp_lab/include/dsp_lab'/name
 old=p.read_text();method='''    // Sufficient certificate only: active history is canonical +0 and coefficients finite.
    // Preconditions: supported CMSIS kernel, round-to-nearest, no concurrent mutation.
    bool canonicalZeroHistory() const noexcept {
        const auto taps=stride_==1?fir_.numTaps:decimator_.numTaps;
        if(!taps)return false;
        for(std::size_t i=0;i<taps;++i)if(!std::isfinite(reversed_[i]))return false;
        const TYPE zero=0;
        for(std::size_t i=0;i+1<taps;++i)
            if(std::memcmp(&state_[i],&zero,sizeof(TYPE))!=0)return false;
        return true;
    }
'''.replace('TYPE',typ)
 new=old.replace('#include <dsp/filtering_functions.h>','#include <dsp/filtering_functions.h>\n#include <cmath>\n#include <cstring>').replace('    void reset() noexcept',method+'    void reset() noexcept');p.write_text(new)
 patch+=difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+name,tofile='b/src/dsp_lab/include/dsp_lab/'+name)
(out/'dsp-lab.patch').write_text(''.join(patch))
(root/'dsp-lab/docs/ZERO_STATE_CERTIFICATE.md').write_text('''# CMSIS canonical zero history certificate
`bool canonicalZeroHistory() const noexcept` is a sufficient, allocation-free O(taps) query on configured CmsisFirF32/F64. It scans only the first numTaps-1 active history words and finite coefficients; it rejects signed negative zero, subnormals and nonfinite history. Scratch, SIMD padding and stale block suffix do not affect future kernel output because CMSIS overwrites them before reading. Reset explicitly clears all storage. Query does not change state, latency or processing. Caller owns synchronization, valid stride-divisible blocks and round-to-nearest arithmetic. No zero input is implied by a zero history: caller must separately guarantee every forthcoming consumed input is canonical +0 and no nonfinite multiply/postgain/control creates a source. This is not a full-engine silence certificate.

A finite FIR with N taps needs at most N-1 consumed canonical zero samples to remove prior active input history (rounded up to legal stride blocks). For cascades, sum finite supports at their respective rates, include phase and explicit delays, and require zero-preserving memoryless maps. An IIR or upstream Color tail has no such fixed bound. Never infer this certificate from external silence or from last output alone. Negative zero is conservatively rejected for future bit-preserving substitution; arbitrary IEEE rounding modes and target FTZ policies are not qualified. Under the tested supported kernels and nearest rounding, +0 future inputs with finite coefficients produce +0 outputs and leave zero active history. Do not clear a tail early. Continued input processing remains the control.
''')
(out/'ZERO_STATE_CERTIFICATE.md').write_text((root/'dsp-lab/docs/ZERO_STATE_CERTIFICATE.md').read_text())
