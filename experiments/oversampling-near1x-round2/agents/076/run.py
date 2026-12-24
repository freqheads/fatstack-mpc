"""Distinct dynamic-knee qualification of actual reduced/LUT/vector evaluators."""
from pathlib import Path
import subprocess, shutil, json, difflib
from dsp_lab.cpp import include_flags
from dsp_lab.provenance import sha256, write_json
HERE=Path(__file__).resolve().parent
OUT=Path('/private/tmp/fatstack-r2-076'); SH=OUT/'dsp-lab'
INC=SH/'src/dsp_lab/include/dsp_lab'; INC.mkdir(parents=True,exist_ok=True)
for src in [Path('/private/tmp/fatstack-r2-037/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_tanh_reduced.hpp'),Path('/private/tmp/fatstack-r2-038/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_tanh_lut.hpp'),HERE.parent/'043/block.hpp']:
 shutil.copy(src,INC/('runtime_softclip_block.hpp' if src.name=='block.hpp' else src.name))
test=SH/'tests/cpp/rapid_knee.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text(r'''#include <dsp_lab/runtime_softclip_block.hpp>
#include <cstdio>
#include <fstream>
#include <cstring>
#include <cassert>
using namespace dsp_lab::runtime;
int main(){CubicTanhLut<> lut;std::ofstream raw("/private/tmp/fatstack-r2-076/input.bin",std::ios::binary);std::printf("[");bool comma=false;
for(int factor:{2,4,8})for(int scenario=0;scenario<3;++scenario){double maxr=0,maxl=0,maxb=0,maxfresh=0;unsigned badr=0,badl=0,badb=0,badfresh=0;unsigned count=0;
for(int n=0;n<8192;++n){float x[8],k[8],r[8],v[8];float a=(n&1)?.9999f:.01f,b=(n&1)?.01f:.9999f;
for(int p=0;p<factor;++p){k[p]=scenario==0?a:scenario==1?float(double(a)+(double(b)-a)*double(p)/factor):((n+p)%5==0?1.f:float((n*13+p*37)%1000)/1000.f);
// Directed LUT-cell crossings plus a dense argument grid; signed numeric probes only.
float arg=scenario==2?std::nextafter(float((n*17+p)%512)*10.f/512.f,((n+p)&1)?INFINITY:-INFINITY):float((n*31+p*13)%16001)/1000.f;
x[p]=std::copysign(std::fma(arg,1.f-k[p],k[p]),((n+p)&1)?-1.f:1.f);r[p]=softClip(x[p],k[p]);v[p]=x[p];raw.write(reinterpret_cast<char*>(&x[p]),4);raw.write(reinterpret_cast<char*>(&k[p]),4);
float reduced=softClipWithTanh(x[p],k[p],tanhReducedFloat),table=softClipWithTanh(x[p],k[p],lut);maxr=std::max(maxr,double(std::abs(reduced-r[p])));maxl=std::max(maxl,double(std::abs(table-r[p])));badr+=std::memcmp(&reduced,&r[p],4)!=0;badl+=std::memcmp(&table,&r[p],4)!=0;
// Recomputing the scalar tail per lane is a correctness witness, not a CPU proposal.
float fresh=x[p];softClipReducedBlock(&fresh,1,k[p]);maxfresh=std::max(maxfresh,double(std::abs(fresh-reduced)));badfresh+=std::memcmp(&fresh,&reduced,4)!=0;++count;}
// Deliberately invalid use of the actual constant-knee SIMD API on changing lanes.
softClipReducedBlock(v,factor,k[0]);for(int p=0;p<factor;++p){maxb=std::max(maxb,double(std::abs(v[p]-r[p])));badb+=std::memcmp(v+p,r+p,4)!=0;}}
if(comma)std::printf(",");comma=true;std::printf("{\"factor\":%d,\"scenario\":%d,\"samples\":%u,\"reduced_max_abs\":%.17g,\"lut_max_abs\":%.17g,\"reduced_nonexact\":%u,\"lut_nonexact\":%u,\"constant_batch_max_abs\":%.17g,\"constant_batch_nonexact\":%u,\"fresh_lane_vs_reduced_max_abs\":%.17g,\"fresh_lane_vs_reduced_nonexact\":%u}",factor,scenario,count,maxr,maxl,badr,badl,maxb,badb,maxfresh,badfresh);assert(maxr<1e-6&&maxl<1e-6&&badfresh==0);if(scenario)assert(maxb>.01);}
std::puts("]");}
''')
commands=[]; rows=None
for mode,extra in [('native',[]),('sanitized',['-fsanitize=address,undefined'])]:
 binary=OUT/mode
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(INC.parent),*include_flags(),*extra,str(test),'-o',str(binary)]
 commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 observed=json.loads(subprocess.check_output([str(binary)],text=True));assert rows is None or rows==observed;rows=observed
patch=''.join(''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(SH)))) for f in [*INC.glob('*.hpp'),test])
(HERE/'dsp-lab.patch').write_text(patch)
write_json(HERE/'result.json',dict(worker_id='076',question='Actual reduced-rational/LUT tanh under rapidly changing per-phase knee; constant SIMD batch contract',kind='experiment',status='completed',method='Isolated actual037 reduced-rational,038 cubicLUT,043 constant-knee NEON block; all current knees recomputed per phase. Baseline constant-per-batch, rapid within-batch linear ramp, and LUT-cell-adjacent heterogeneous lanes. Full generated records retained without fit/crop. Engineering preservation only; no intentional target redesign.',commands=commands+[ ['run',str(OUT/'native')],['run',str(OUT/'sanitized')] ],scalar_results=dict(samples=sum(r['samples'] for r in rows),worst_reduced=max(r['reduced_max_abs'] for r in rows),worst_lut=max(r['lut_max_abs'] for r in rows),worst_invalid_constant_batch=max(r['constant_batch_max_abs'] for r in rows),fresh_lane_exact_to_reduced=all(r['fresh_lane_vs_reduced_nonexact']==0 for r in rows),sanitizers='ASAN/UBSAN passed'),cases=rows,hashes={str(f):sha256(f) for f in [Path(__file__),test,*INC.glob('*.hpp'),OUT/'native',OUT/'sanitized',OUT/'input.bin',HERE/'dsp-lab.patch']},conclusion='Correct per-sample normalization retains small observed reduced/LUT approximation errors under rapid knees. Constant-knee vector API cannot span a varying-knee phase group: direct negative control produces large errors. No stale detector/interval metadata used; this audits actual approximation evaluation and SIMD API contract, distinct from051/074.',limits=['Isolated native AppleARM64 curves only, not full wrapper original-record screens or actual MPC.','No CPU timing, hardware, listening, alias/fidelity-over1x or integrated-state proof.','Synthetic numeric stress knees exceed plausible smoothed production slew; adversarial API-contract test, not observed production defect.','Sampled bounds, not formal interval proofs. Existing API remains constant-knee; per-lane scalar witness is not a proposed performant implementation.'],candidate_path=None))
print(json.dumps(json.loads((HERE/'result.json').read_text())['scalar_results']))
