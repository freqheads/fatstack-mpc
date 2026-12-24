from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
from dsp_lab.cpp import get_include
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-004');OUT.mkdir(exist_ok=True)
S=OUT/'dsp-lab';inc=S/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp').read_text()
(inc/'runtime_fir_f32.hpp').write_text(base)
h=base.replace('#include <algorithm>','#include <algorithm>\n#include <arm_neon.h>').replace('class FirF32 {','class NeonFirF32 {')
a=h.index('            float a=0,b=0,c=0,d=0;');b=h.index('\n        }\n        for(;n<outputs;',a)
h=h[:a]+'''            float32x4_t accumulator=vdupq_n_f32(0.f);
            for(std::size_t k=0;k<coeffs_.size();++k) {
                const auto j=static_cast<std::ptrdiff_t>(k);
                float32x4_t samples;
                if(stride_==1) samples=vld1q_f32(p-j);
                else {float lane[4]={p[-j],p[std::ptrdiff_t(stride_)-j],p[std::ptrdiff_t(2*stride_)-j],p[std::ptrdiff_t(3*stride_)-j]};samples=vld1q_f32(lane);}
                accumulator=vaddq_f32(accumulator,vmulq_n_f32(samples,coeffs_[k]));
            }
            vst1q_f32(output+n,accumulator);'''+h[b:]
(inc/'runtime_fir_neon_f32.hpp').write_text(h)
docs=S/'docs/api/runtime_fir_neon_f32.md';docs.parent.mkdir(parents=True,exist_ok=True);docs.write_text('''# NEON Float32 FIR experiment\n\nNeonFirF32 has the same interface, coefficient newest-first order, stride, reset,\ncapacity and error contracts as FirF32. Four lanes are four output samples, so\neach output retains scalar newest-first tap accumulation. Explicit vmul+vadd\nrequires -ffp-contract=off; no FMA or horizontal reduction. AArch64 NEON only.\nStride1 loads contiguous samples; larger strides gather four samples. Setup\nallocates; process allocates nothing. PolyphaseFirF32<NeonFirF32> is supported.\nThis is an alternative shared proposal, NOT a CMSIS backend: local CMSIS has\nonly f64 sources. Example: NeonFirF32 k; k.configure({1.f},64); then process\ndisjoint float arrays with count<=64. Full shared-suite/package acceptance pending.\n''')
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';old=p.read_text();p.write_text(old.replace('runtime_fir_f32.hpp','runtime_fir_neon_f32.hpp').replace('using Kernel=dsp_lab::runtime::FirF32;','using Kernel=dsp_lab::runtime::NeonFirF32;'))
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),p.read_text().splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
patch=''
for f in [inc/'runtime_fir_f32.hpp',inc/'runtime_fir_neon_f32.hpp',docs]:patch+=''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+f.relative_to(S).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text());commands=[]
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
rows=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=r.workload(name,48000)
 for policy in ('1x','2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,policy)
  y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,policy)
  rows.append({'workload':name,'factor':policy,'block':37,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':study.score(ref,y,48000)})
for name in ('busy_transients','quiet_to_hot'):
 x,controls=r.workload(name,48000)
 ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/auto.dylib')),x,48000,511,controls,'8x')
 y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,511,controls,'8x')
 rows.append({'workload':name,'factor':'Auto8','block':511,'metrics':study.score(ref,y,48000),'trace':trace})
result={'worker_id':'004','question':'CMSIS Float32/NEON full nonlinear resampler','kind':'experiment','status':'neon_alternative_tested_cmsis_blocked','method':'Private DSP Lab NEON four independent output lanes, explicit separate multiply/add, newest-first tap order and001API. Full native Apple ARM64 SDK wrapper, nonlinear up/down Float32; legacy core still CMSISf64. Complete original stereo records, zero alignment/fitting.','commands':commands,'hashes':{'recipe':sha256(Path(__file__)),'kernel':sha256(inc/'runtime_fir_neon_f32.hpp'),'candidate':sha256(p),'manual':sha256(OUT/'manual.dylib'),'auto':sha256(OUT/'auto.dylib')},'scalar_results':{'cases':len(rows),'screen_passes':sum(x['metrics']['screen_pass'] for x in rows),'unequal_words':sum(x['metrics']['unequal_float_words'] for x in rows)},'cases':rows,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib'),'src':str(stage),'shared_include':str(inc.parent)},'conclusion':'NEON lane strategy preserves001 arithmetic on tested whole records; CMSISf32 implementation is blocked because local checkout only has four f64 C sources. No CMSISf32 claim.','limits':['No timings, CPU benefit or near1x result. Root may run serial full-callback pairs.','No hardware/listening or full2/4/8ceiling/versionedstate integration.','Equality to001 is not independent reference fidelity;001 retains old filter/upstreamalias limitations.','No CMSIS Float32 source fetched or SDK/shared source changed.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
