from pathlib import Path
import shutil,difflib,json,hashlib
ROOT=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-048')
assert not STAGE.exists(), 'fresh stage required'
STAGE.mkdir()
shared=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
shutil.copytree(shared,STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','__pycache__','.venv','build','dist','*.egg-info'))
# Use the actual corrected baseline headers (the shared checkout is older).
base=Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab')
pvt=STAGE/'dsp-lab'; inc=pvt/'src/dsp_lab/include/dsp_lab'
for name in ['runtime_fir_f32.hpp','runtime_cmsis_fir_f32.hpp']:
 shutil.copy2(base/'src/dsp_lab/include/dsp_lab'/name,inc/name)
originals={str(p.relative_to(pvt)):p.read_text() for p in [inc/'runtime_cmsis_fir_f32.hpp']}
h=inc/'runtime_cmsis_fir_f32.hpp'; t=h.read_text(); t=t.replace('namespace dsp_lab { namespace runtime {','extern "C" void dsp_lab_cmsis_fir_scatter_f32(const arm_fir_instance_f32*,const float*,float*,uint32_t,uint32_t);\nnamespace dsp_lab { namespace runtime {',1)
t=t.replace('    bool process(const float* input', '''    const std::vector<float>& stateWords() const noexcept { return state_; }
    bool processScattered(const float* input,float* output,std::size_t count,unsigned outputStride) noexcept {
        if(reversed_.empty() || stride_!=1 || count>maximum_ || !outputStride)return false;
        if(!count)return true;
        if(!input || !output)return false;
        dsp_lab_cmsis_fir_scatter_f32(&fir_,input,output,uint32_t(count),outputStride);
        return true;
    }
    bool process(const float* input''',1); h.write_text(t)
p=inc/'runtime_fir_f32.hpp'; t=p.read_text(); start=t.index('template<class Kernel> class PolyphaseFirF32'); end=t.index('\n}} // namespace',start)
cls=t[start:end].replace('PolyphaseFirF32','PolyphaseScatterFirF32')
cls=cls.replace('    std::vector<float> scratch_;\n','')
cls=cls.replace('scratch_.assign(maximum,0.);','').replace('        scratch_.resize(maximum);\n','').replace('std::fill(scratch_.begin(),scratch_.end(),0.);','')
cls=cls.replace('std::size_t bytes=scratch_.capacity()*sizeof(float);','std::size_t bytes=0;')
cls=cls.replace('if(!phases_[phase].process(input,scratch_.data(),count))return false;\n            for(std::size_t n=0;n<count;++n)output[n*phases_.size()+phase]=scratch_[n];','if(!phases_[phase].processScattered(input,output+phase,count,unsigned(phases_.size())))return false;')
(inc/'runtime_polyphase_scatter_f32.hpp').write_text('#pragma once\n#include "runtime_cmsis_fir_f32.hpp"\nnamespace dsp_lab { namespace runtime {\n'+cls+'\n}}\n')
# Extract only the pinned vendor NEON body and change destination stores.
src=Path('/private/tmp/fatstack-r2-cmsis/Source/FilteringFunctions/arm_fir_f32.c').read_text(encoding='utf-8-sig')
s=src.index('ARM_DSP_ATTRIBUTE void arm_fir_f32(',src.index('#if defined(ARM_MATH_NEON)'))
e=src.index('\n#else',s)
body=src[s:e].replace('void arm_fir_f32(','void dsp_lab_cmsis_fir_scatter_f32(',1).replace('uint32_t blockSize)','uint32_t blockSize, uint32_t outputStride)',1)
for acc in ['accv0','accv1']:
 old=f'vst1q_f32(pDst,{acc});\n      pDst += 4;'
 new='\n      '.join(f'pDst[{i}*outputStride]=vgetq_lane_f32({acc},{i});' for i in range(4))+'\n      pDst += 4*outputStride;'
 assert old in body; body=body.replace(old,new)
assert body.count('*pDst++ = acc;')==1
body=body.replace('*pDst++ = acc;','*pDst = acc; pDst += outputStride;')
native=pvt/'src/dsp_lab/native/cmsis_fir_scatter_f32.c'
body=body.replace('   float32_t *pState = S->pState;', '   size_t outputPosition=0;\n   float32_t *pState = S->pState;',1)
for i in range(4): body=body.replace(f'pDst[{i}*outputStride]',f'pDst[outputPosition+{i}*outputStride]')
body=body.replace('pDst += 4*outputStride;','outputPosition += 4*outputStride;').replace('*pDst = acc; pDst += outputStride;','pDst[outputPosition] = acc; outputPosition += outputStride;')
native.write_text(src[:src.index('#include')]+ '#include "arm_compiler_specific.h"\n#include "dsp/filtering_functions.h"\n#if !defined(ARM_MATH_NEON)\n#error "Private scatter prototype requires pinned NEON backend"\n#endif\n'+body+'\n')
shutil.copy2('/private/tmp/fatstack-r3-post-balanced/src/GuardbandCoefficients.h',STAGE/'GuardbandCoefficients.h')
# Reproducible addition/modification patch relative to the explicit corrected-header parent.
patch=''
for f in [h,inc/'runtime_polyphase_scatter_f32.hpp',native]:
 rel=str(f.relative_to(pvt)); before=originals.get(rel,'')
 patch+=''.join(difflib.unified_diff(before.splitlines(True),f.read_text().splitlines(True),fromfile=('a/'+rel if before else '/dev/null'),tofile='b/'+rel))
(ROOT/'dsp-lab.patch').write_text(patch)
(ROOT/'source-lock.json').write_text(json.dumps({'objective':'exact same-policy scalar/NEON destination-scatter equivalence; no timing','cmsis_source_sha256':hashlib.sha256(src.encode()).hexdigest(),'inputs':'deterministic diagnostic impulse, alternating/noise, silence and knee ramps in probe.cpp; no fitting','policies':['-O2 -ffp-contract=off -fno-fast-math','-O2 SDK-default contraction'],'patch_parent':'actual DSP Lab checkout plus corrected baseline runtime_fir_f32.hpp/runtime_cmsis_fir_f32.hpp copied from corrected CMSIS stage','sources':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [h,inc/'runtime_polyphase_scatter_f32.hpp',native,STAGE/'GuardbandCoefficients.h']}},indent=2)+'\n')
print(STAGE)
