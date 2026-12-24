from pathlib import Path
import shutil,subprocess,json,hashlib,datetime,difflib
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-049')
assert not stage.exists(), 'fresh stage required'
stage.mkdir()
source=Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab')
shutil.copytree(source,stage/'dsp-lab')
header='''#pragma once
#include "runtime_cmsis_fir_f32.hpp"
namespace dsp_lab { namespace runtime {
// Independent state: CMSIS cannot accept two pState pointers in a call.
class CmsisStereoBlocksF32 {
    CmsisFirF32 lanes_[2];
public:
    void configure(const std::vector<float>& c,std::size_t maximum,unsigned stride=1) {
        for(auto& lane:lanes_)lane.configure(c,maximum,stride);
    }
    void reset() noexcept { for(auto& lane:lanes_)lane.reset(); }
    bool process(const float* const* left,const float* const* right,
                 float* const* outLeft,float* const* outRight,
                 const std::size_t* counts,std::size_t blocks) noexcept {
        // Block-major/channel-minor, versus baseline channel-major/block-minor.
        for(std::size_t b=0;b<blocks;++b)
            if(!lanes_[0].process(left[b],outLeft[b],counts[b]) ||
               !lanes_[1].process(right[b],outRight[b],counts[b]))return false;
        return true;
    }
};
}}
'''
contract='''# Private proposal: CmsisStereoBlocksF32

`configure(coefficients, maximum, stride)` allocates two independent CmsisFirF32
states. Arguments and coefficient ordering inherit that API. `reset()` clears
both states. `process(left, right, outLeft, outRight, counts, blocks)` receives
arrays of nonoverlapping planar Float32 block pointers and sample counts, all
valid for the call. Each count must be <= maximum and divisible by stride;
output capacity is count/stride. Empty blocks are accepted. Configuration must
precede use. No allocation occurs during process/reset. An invalid later block
can return false after earlier blocks have advanced; validate descriptors first
when atomic validation is needed. Invalid outer pointer arrays are outside contract.

The changed execution is block-major/channel-minor rather than channel-major/
block-minor. Each CMSIS call keeps its original per-channel block count and
coefficient/state pointer. This preserves arithmetic and latency for this
schedule but still requires two CMSIS calls per stereo block. There is no
channel-count or second-state argument in arm_fir_f32/arm_fir_decimate_f32.
Concatenating streams into one call connects histories and is invalid. No
resampling latency or postgain is introduced here. No concurrency or aliasing is
supported. Rounding, signed zeros, subnormals and nonfinite behavior are inherited
unchanged from the compiled vendor kernel. This is not a sanitizing boundary.

Runnable bounded example: the retained agents/049/probe.cpp compiled by run.py.
The proposal is private and is not a consumer integration or performance claim.
'''
hp=stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_stereo_blocks_f32.hpp'
hp.write_text(header)
dp=stage/'dsp-lab/docs/proposals/cmsis-stereo-blocks-f32.md';dp.parent.mkdir(exist_ok=True);dp.write_text(contract)
(out/'runtime_cmsis_stereo_blocks_f32.hpp').write_text(header)
(out/'CONTRACT.md').write_text(contract)
patch=''
for name,txt in [('src/dsp_lab/include/dsp_lab/runtime_cmsis_stereo_blocks_f32.hpp',header),('docs/proposals/cmsis-stereo-blocks-f32.md',contract)]:
 patch+=''.join(difflib.unified_diff([],txt.splitlines(True),fromfile='/dev/null',tofile='b/'+name))
(out/'dsp-lab.patch').write_text(patch)
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
objs=sorted(Path('/private/tmp/fatstack-r2-023/objects').glob('*.o'))
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16',str(out/'probe.cpp')]
commands={p:base+flags+[str(x) for x in objs]+['-o',str(stage/p)] for p,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]}
files=[out/'probe.cpp',out/'run.py',hp,dp]+objs+list((stage/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('runtime*fir*f32.hpp'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'input_recipe':'factors1/2/4/8;128groups*3blocks; block sizes1/37/64 times stride; four scenarios; asymmetric deterministic polynomial, equality then divergence, signed zero/subnormal, NaN/Inf; reset group63; startup/tails; deterministic formulas in probe.cpp','source_sha256':{str(x):sha(x) for x in files},'commands':commands,'vendor_policy':json.loads(Path('/private/tmp/fatstack-r2-023/objects/build.json').read_text())}
(out/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n')
rows={}
for p,cmd in commands.items():
 c=subprocess.run(cmd,text=True,capture_output=True);r={'compile_returncode':c.returncode,'compiler_stderr':c.stderr}
 if c.returncode==0:
  x=subprocess.run([str(stage/p)],text=True,capture_output=True);r.update(returncode=x.returncode,stdout=x.stdout,stderr=x.stderr,binary_sha256=sha(stage/p))
  if x.returncode==0:r['scalars']=json.loads(x.stdout)
 rows[p]=r
(out/'measurements.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
