from pathlib import Path
import json,hashlib,shutil,subprocess,difflib
A=Path(__file__).resolve().parent
S=Path('/private/tmp/fatstack-r4-092'); S.mkdir()
R=Path('/private/tmp/fatstack-r4-transparency-holds')
D=S/'dsp-lab'; shutil.copytree(R/'dsp-lab',D,ignore=shutil.ignore_patterns('.git','build','dist','*.egg-info','__pycache__'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=list((R/'long/src').glob('*'))+list((R/'support/src').glob('*'))+list((R/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('runtime*'))
lock={str(p):sha(p) for p in files if p.is_file()}
header='''#pragma once
#include <cstdint>
#include <cstring>
namespace dsp_lab::runtime {
// Exact IEEE binary32 word equality: preserves signed zero and NaN payload.
// No FP operations, allocation, state, normalization or environment changes.
inline bool exactFloatWord(float a,float b) noexcept {
 static_assert(sizeof(float)==sizeof(std::uint32_t));
 std::uint32_t x,y;std::memcpy(&x,&a,4);std::memcpy(&y,&b,4);return x==y;
}
}
'''
p=D/'src/dsp_lab/include/dsp_lab/runtime_exact_word_audit.hpp';p.write_text(header)
doc='''# Exact-word audit proposal\n`dsp_lab::runtime::exactFloatWord(float,float) noexcept` compares copied binary32 words, including zero sign and NaN payload. Caller supplies binary32 values; no numerical tolerance, normalization, FP-environment edits, ownership, allocation, reset, or latency. Same-word NaNs compare equal; different-word zeros compare unequal. This is an audit comparator, never a numerical validity certificate. Runnable example and behavioral negative control: worker092/probe.cpp. Not installed or integrated.\n'''
(D/'docs/proposals/exact-word-audit.md').write_text(doc)
(A/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_exact_word_audit.hpp'))+''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/proposals/exact-word-audit.md')))
cpp='''#include <dsp_lab/runtime_exact_word_audit.hpp>
#include <dsp_lab/runtime_tanh_lut.hpp>
#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include <cstdio>
#include <limits>
using namespace dsp_lab::runtime;
unsigned word(float x){unsigned u;std::memcpy(&u,&x,4);return u;}
int main(){float nz=-0.f,pz=0.f,nan=std::numeric_limits<float>::quiet_NaN();CubicTanhLut<> lut;VariationWindow<2,81> v;
auto bad=v.push({double(nan),0});int invalid=0;for(int i=0;i<81;++i)invalid+=!v.push({0,0}).finite;
float a=softClipWithTanh(nan,.9f,lut),b=softClipWithTanh(-nan,.9f,lut);
volatile double dz=-0.;float cast=float(dz);
std::printf("{\\"cast_negative_zero_word\\":%u,\\"finite_saturate_negative_zero_word\\":%u,\\"nan_clip_word\\":%u,\\"negative_nan_clip_word\\":%u,\\"lut_negative_zero_word\\":%u,\\"strict_zero_equal\\":%s,\\"normalized_zero_equal\\":%s,\\"nan_oddness_exact\\":%s,\\"variation_nonfinite_accepted\\":%s,\\"subsequent_invalid_frames\\":%d}\\n",word(cast),word(finiteSaturate(nz)),word(a),word(b),word(lut(nz)),exactFloatWord(nz,pz)?"true":"false",(nz==pz)?"true":"false",exactFloatWord(-a,b)?"true":"false",bad.finite?"true":"false",invalid);
return exactFloatWord(nz,pz)||!(nz==pz)||word(a)!=0||word(b)!=0||bad.finite||invalid!=80;
}
'''
(A/'probe.cpp').write_text(cpp)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(D/'src/dsp_lab/include'),str(A/'probe.cpp'),'-o',str(S/'probe')]
plan={'worker':'092','objective':'Current root candidate source-path audit, not classification worker042; no audio invalid-state processing','root_candidate':str(R),'candidate_lock_status':'Source snapshot only, no assertion of final execution lock','sources':lock,'new_sources':{'probe.cpp':sha(A/'probe.cpp'),'private_header':sha(p),'patch':sha(A/'dsp-lab.patch')},'commands':[cmd,[str(S/'probe')]],'inputs':['-0','+0','positive/negative quiet NaN','81 zero frames after nonfinite variation event'],'gates':'strict word inequality must reject signed-zero normalization; NaN clip oddness must fail; variation invalidation lasts 80 subsequent frames','no_clock_or_audio':True}
(A/'PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
r=subprocess.run(cmd,capture_output=True,text=True);(A/'build.log').write_text(r.stdout+r.stderr)
if r.returncode:raise RuntimeError(r.stderr)
r=subprocess.run([str(S/'probe')],capture_output=True,text=True);(A/'scalars.json').write_text(r.stdout)
(A/'execution.json').write_text(json.dumps({'compile_returncode':0,'run_returncode':r.returncode,'binary_sha256':sha(S/'probe'),'scalars_sha256':sha(A/'scalars.json'),'plan_sha256':sha(A/'PLAN.json')},indent=2))
assert r.returncode==0,r.stdout
