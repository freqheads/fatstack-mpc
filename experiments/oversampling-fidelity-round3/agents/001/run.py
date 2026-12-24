"""Consolidate the selected private shared APIs and execute their contracts."""
from pathlib import Path
import json,shutil,subprocess,difflib,re
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r3-001')
BASE=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
SELECTED=Path('/private/tmp/fatstack-r2-096/dsp-lab')
SH=OUT/'dsp-lab'
assert not OUT.exists(),'Use fresh private stage'
OUT.mkdir()
shutil.copytree(BASE,SH,ignore=shutil.ignore_patterns('.git','.venv','__pycache__','build','dist','*.egg-info','.pytest_cache'))
shutil.copytree(SELECTED/'src/dsp_lab/include',SH/'src/dsp_lab/include',dirs_exist_ok=True)
# Use a single selected baseline, not repeated conflicting patch additions.
shutil.copyfile('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/cmsis.py',SH/'src/dsp_lab/cmsis.py')
inc=SH/'src/dsp_lab/include'
p=inc/'dsp_lab/runtime_fir_f32.hpp';s=p.read_text();needle='    void reset() noexcept {std::fill(state_.begin(),state_.end(),0.);}'
assert s.count(needle)==1
s=s.replace(needle,'''    bool copySignalStateFrom(const FirF32& other) noexcept {
        if(coeffs_.empty() || maximum_!=other.maximum_ || stride_!=other.stride_ || coeffs_.size()!=other.coeffs_.size() ||
           state_.size()!=other.state_.size() || std::memcmp(coeffs_.data(),other.coeffs_.data(),coeffs_.size()*sizeof(float))!=0)return false;
        std::copy(other.state_.begin(),other.state_.end(),state_.begin());return true;
    }
'''+needle);p.write_text(s)
doc=(SH/'docs/api/runtime_f32_selected.md');doc.write_text('''# Selected experimental Float32 runtime APIs

This private proposal consolidates one compatible baseline for FirF32,
PolyphaseFirF32, CmsisFirF32, CubicTanhLut, tanhReducedFloat and the optional
uniform-region softclip block. It does not select the conflicting zero-tail or
history-prime extensions from the previous study. No installed consumer pin is
changed.

## FIR buffers and state

`configure(coefficients, maximum, stride=1)` takes newest-input-first Float
coefficients, an input-frame capacity and phase-zero decimation stride. It
allocates/reset state outside processing, throws invalid_argument for empty or
more than65535 taps, zero capacity, invalid stride or a capacity not divisible
by stride, and length_error for impossible state extents. Scalar FirF32 uses
ordered Float multiplication/addition; CMSIS uses its own reduction order and
requires matching C/header ARM_MATH_NEON settings. Never assume scalar/CMSIS
word equality. Coefficients stay owned by each instance.

`process(input, output, count) noexcept -> bool` processes the complete input
history and writes count/stride outputs. It rejects unconfigured or oversized
counts, nondividing counts and null nonempty buffers. A configured count0 is
successful with no access. Calls allocate nothing; input/output overlap must
follow the concrete kernel contract. Polyphase input and output are explicitly
disjoint; output holds count*factor time-interleaved phase samples. Configure
coefficient scaling explicitly in the caller. No extra latency beyond the FIR
phase/group response is introduced. No concurrent calls on an instance.

`reserve(maximum)` may allocate, retains signal history and never shrinks.
`reset()` clears histories without allocation. `storageBytes()` reports owned
vector payload capacity, excluding object/allocator/stack overhead.
`copySignalStateFrom(other) noexcept -> bool` requires identical coefficients,
capacity, stride and state shape, copies owned signal values without replacing
ownership or pointers, and allocates nothing. Scalar and CMSIS both provide the
method. Incompatible scalar/CMSIS copies fail before changing state; unconfigured scalar copies return false. A
polyphase copy can change earlier phases before a later phase failure: callers
must ensure identical configurations. Scratch is not signal state.

Example: configure two FirF32 objects with `{.5f,.5f}`,64; process one input
block, then copySignalStateFrom to establish independent equal histories.
Selected CMSIS coefficients have four zero guards and state has eight extra
Float guards; logical taps and output count are unchanged. The optional
external CMSIS source remains Apache-2.0; no vendor C source is copied here.

## Nonlinear evaluators

`CubicTanhLut<N=512,SaturateFloatPlateau=false>` owns values/slopes, initialized
outside processing with std::tanh. Dimensionless Float evaluation is stateless,
nonallocating, zero buffering latency. Explicit true enables the native
Float plateau shortcut at abs(x)>=10; default false retains the original
std::tanh fallback. Construction/arithmetic varies by platform. No universal
approximation bound is claimed.

`tanhReducedFloat(x) noexcept` uses the retained quarter-range rational and two
double-angle steps, preserving tiny signed inputs and saturating at abs>=10.
`softClipWithTanh(input,knee,evaluator)` sanitizes input/knee and uses the
explicit shifted/scaled Float FMA curve. The caller maps physical controls.
The evaluator must be nonallocating and nonthrowing.

`softClipReducedBlockPolicy<UniformRegions=false>(values,count,knee) noexcept`
transforms exactly count contiguous samples in place; count0 accesses none.
Knee is clamped0..1 with nonfinite mapped1; NaN input becomes0 and infinities
become signedFLTMAX. ARM64 uses explicit SIMD FMA/division; tails and other
architectures use the scalar primitive. The legacy softClipReducedBlock entry
calls false. True elides evaluator work only for all-linear or safely
all-saturated four-lane groups. Saturation guard fma(16,1-knee,knee) is wider
than the normalized evaluator plateau10. It has no owned state, allocation or
latency. Skipped math may change exception status flags; trap/status equivalence
is not claimed. Example: softClipReducedBlockPolicy<true>(buffer,128,.95f).

## Integration and evidence limits

All selected headers resolve through this one private include tree. Standalone
include builds and concrete contracts accompany this proposal. The generic
compile_fir/compile_f32 build dispatcher retains compile_f64 compatibility.
Python package data already includes include/dsp_lab/*.hpp and MANIFEST.in
includes C++ contracts/API Markdown. Wheel/sdist construction is an actual
separate check; missing offline build backend remains a blocker if unavailable.
No full shared suite, published pin, MPC execution, listening or CPU claim follows
from these contracts.
''')
p=SH/'docs/RUNTIME_DSP.md';p.write_text(p.read_text()+'\n## Selected experimental Float32 proposals\n\nSee [the consolidated API and contracts](api/runtime_f32_selected.md). These remain optional private research, not production defaults.\n')
cpp=SH/'tests/cpp';cpp.mkdir(exist_ok=True)
inputs={'cmsis_f32':'/private/tmp/fatstack-r2-023/dsp-lab/tests/cpp/cmsis_f32.cpp','state_copy':'/private/tmp/fatstack-r2-041/dsp-lab/tests/cpp/state_copy.cpp','tanh_lut':'/private/tmp/fatstack-r2-038/dsp-lab/tests/cpp/tanh_lut.cpp','block':'/private/tmp/fatstack-r2-043/dsp-lab/tests/cpp/block.cpp','grid':'/private/tmp/fatstack-r2-043/dsp-lab/tests/cpp/grid.cpp','uniform_softclip':'/private/tmp/fatstack-r2-uniform-clip/dsp-lab/tests/cpp/uniform_softclip.cpp'}
for name,v in inputs.items():shutil.copyfile(v,cpp/(name+'.cpp'))
(cpp/'scalar_state_copy.cpp').write_text('''#include <dsp_lab/runtime_fir_f32.hpp>
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){unsigned n=0;dsp_lab::runtime::FirF32 empty;assert(!empty.copySignalStateFrom(empty));for(unsigned stride:{1u,2u,4u,8u}){dsp_lab::runtime::FirF32 a,b,c;a.configure({.25f,.5f,.25f},64,stride);b.configure({.25f,.5f,.25f},64,stride);c.configure({1.f},64,stride);float x[64],y[64],z[64];for(int i=0;i<64;++i)x[i]=(i%7-3)*.125f;a.process(x,y,64);assert(b.copySignalStateFrom(a));assert(!b.copySignalStateFrom(c));for(int i=0;i<64;++i)x[i]=(i%11-5)*.1f;assert(a.process(x,y,64));assert(b.process(x,z,64));assert(std::memcmp(y,z,64/stride*4)==0);++n;}dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32>a,b;a.configure({.1f,.2f,.3f,.4f,.5f},2,64);b.configure({.1f,.2f,.3f,.4f,.5f},2,64);float x[64]={},y[128],z[128];a.process(x,y,64);assert(b.copySignalStateFrom(a));x[3]=1;a.process(x,y,64);b.process(x,z,64);assert(std::memcmp(y,z,512)==0);printf("%u scalar plus1polyphase state-copy contracts passed\\n",n);}
''')
logs=[];commands=[]
def execute(cmd,cwd=None):
 commands.append(cmd);p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True);row={'command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};logs.append(row);return p
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-DARM_MATH_NEON','-DDISABLEFLOAT16','-I/private/tmp/fatstack-r2-cmsis/Include','-I/private/tmp/fatstack-r2-cmsis/PrivateInclude','-I/private/tmp/fatstack-r2-cmsis/ComputeLibrary/Include']
objects=sorted(Path('/private/tmp/fatstack-r2-023/objects').glob('*.o'))
for name in [*inputs,'scalar_state_copy']:
 cmd=common+[str(cpp/(name+'.cpp'))]
 if name in ('cmsis_f32','state_copy'):cmd+=list(map(str,objects))
 cmd+=['-o',str(OUT/name)];r=execute(cmd)
 if not r.returncode:execute([str(OUT/name)])
for header in ['runtime_fir_f32.hpp','runtime_cmsis_fir_f32.hpp','runtime_tanh_lut.hpp','runtime_tanh_reduced.hpp','runtime_softclip_block.hpp']:
 p=OUT/(header+'.cpp');p.write_text('#include <dsp_lab/'+header+'>\n');execute(common+['-fsyntax-only',str(p)])
execute(common+['-fsanitize=address,undefined',str(cpp/'uniform_softclip.cpp'),'-o',str(OUT/'uniform_sanitized')])
execute([str(OUT/'uniform_sanitized')])
build=execute(['/private/tmp/fatstack-1.3-release-venv/bin/python','-m','build','--wheel','--sdist','--no-isolation',str(SH)])
# Generate one baseline-relative consolidated source/API/contract patch.
changes=[]
for p in sorted(SH.rglob('*')):
 if not p.is_file()or any(q in p.parts for q in ('__pycache__','dist','build')):continue
 rel=p.relative_to(SH);original=BASE/rel
 if not original.exists()or original.read_bytes()!=p.read_bytes():
  if p.suffix in ('.hpp','.py','.md','.cpp'):
   old=original.read_text().splitlines(True)if original.exists()else[]
   changes.append(''.join(difflib.unified_diff(old,p.read_text().splitlines(True),fromfile='a/'+str(rel)if original.exists()else'/dev/null',tofile='b/'+str(rel))))
(HERE/'dsp-lab.patch').write_text(''.join(changes))
# Verify selected wrapper header closure against no sibling include directories.
source=Path('/private/tmp/fatstack-r2-uniform-clip/src/Fatstack.cpp')
cmd=common+['-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1','-M',str(source)]
r=execute(cmd);deps=sorted(set(re.findall(r'\S*dsp_lab/\S+\.hpp',r.stdout)));outside=[p for p in deps if not p.startswith(str(SH))]
contracts=[x for x in logs if not '-m' in x['command']and not '-M'in x['command']]
result={'worker_id':'001','question':'Consolidate selected uniform shared APIs,docs,contracts and actual package/include closure','kind':'implementation_and_contracts','status':'bounded_contracts_pass_package_blocked'if all(x['exit']==0 for x in contracts)and not outside else'failed_contracts','method':'Fresh full private DSP Lab source copy plus one selected curated header baseline and compatible build helper; scalar state-copy API closes polyphase kernel interface; seven generic contracts, five standalone headers, one sanitized contract and wrapper header closure. Offline wheel/sdist attempted separately.','commands':commands,'checks':logs,'scalar_results':{'generic_contract_executables':7,'standalone_headers':5,'sanitizer_executables':1,'outside_private_headers':outside,'wrapper_dependency_headers':len(deps),'package_build_exit':build.returncode},'hashes':{'recipe':sha256(Path(__file__)),'patch':sha256(HERE/'dsp-lab.patch'),**{str(p):sha256(p)for p in list(inc.glob('dsp_lab/runtime*32*.hpp'))+list(inc.glob('dsp_lab/runtime*tanh*.hpp'))+list(inc.glob('dsp_lab/runtime_softclip_block.hpp'))+list(cpp.glob('*.cpp'))+objects}},'selected_stage':str(SH),'include_root':str(inc),'dependency_headers':deps,'conclusion':'Selected shared source/API/contracts form one private tree with scalar and CMSIS state-copy interfaces; package build remains blocked by missing offline setuptools/wheel. Conflicting056zero-tail and065prime-history proposals intentionally not selected and remain unresolved, not hidden successful integration.','limits':['No actual full-wrapper audio render or complete shared-suite run, CPU, target execution or listening claim.','Wheel/sdist build failure is retained; package-data declarations and include closure are not a built-package claim.','CMSIS objects reused and hashed; sanitizer contract covers nonlinear standalone code only, not vendor objects.','All new source remains private; no consumer pin/sharedcheckout/publishing changes.']}
write_json(HERE/'result.json',result)
print(json.dumps({'status':result['status'],'scalar_results':result['scalar_results']}))
