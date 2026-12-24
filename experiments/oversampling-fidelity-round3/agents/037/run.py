import json,subprocess,sys,difflib,shutil
from pathlib import Path
sys.path.insert(0,'/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages')
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r3-037');R=H.parents[3]
header=T/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_bounded_symmetric_fir.hpp'
for name in ['probe.cpp']:
 shutil.copy2(H/name,T/name)
p=T/'src/LimiterIsland.h';old=Path('/private/tmp/fatstack-r3-guardband/src/LimiterIsland.h').read_text();new=old.replace('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>','#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\n#include <dsp_lab/runtime_bounded_symmetric_fir.hpp>').replace('std::array<Kernel,2> down,fused;','std::array<dsp_lab::runtime::BoundedSymmetricFirF32,2> down;\n        std::array<Kernel,2> fused;');p.write_text(new)
(H/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
commands=[]; failures=[]
def run(c):
 commands.append(c);r=subprocess.run(c,capture_output=True,text=True)
 if r.returncode:failures.append({'command':c,'code':r.returncode,'stderr':r.stderr})
 return r
c=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(header.parents[1]),'-I/private/tmp/fatstack-r2-096/dsp-lab/src/dsp_lab/include',str(T/'probe.cpp'),'-o',str(T/'probe')]
run(c);probe=run([str(T/'probe')]);metrics=json.loads(probe.stdout)
base=json.loads((R/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text())
c=next(c for c in base['commands'] if str('/private/tmp/fatstack-r3-guardband/adaptive.dylib') in c)
c=[x.replace('/private/tmp/fatstack-r3-guardband/',str(T)+'/') for x in c];c.insert(1,'-I'+str(header.parents[1]));build=run(c)
files=[H/'run.py',H/'probe.cpp',header,T/'probe',p,T/'src/GuardbandCoefficients.h',Path('/private/tmp/fatstack-r2-096/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')]
if (T/'adaptive.dylib').exists():files.append(T/'adaptive.dylib')
result={'worker_id':'037','question':'Bounded symmetric postclip decimator only','kind':'private implementation and numeric falsification','status':'native_probe_pass_wrapper_compiles_not_qualified','method':'Only Path.down uses generic bounded symmetric Float32 MAC; up and fused remain CMSIS. Runtime whole incoming block AND retained history finite/bound gate, bitwise mirrored coefficients, conservative L1 coefficient times bound safety. Unsafe path uses newest-first ordered MAC. Explicit arithmetic regrouping, not exact CMSIS parity. No CPU timing.','commands':commands,'scalar_metrics':metrics,'full_failures':failures,'retained_negative_witness':'Unconditional (FLT_MAX+FLT_MAX)*.25 overflows; ordered .25*FLT_MAX+.25*FLT_MAX finite. New kernel retains finite ordered result, rejects fast path while offending history remains, recovers after eviction.','hashes':{str(p):sha256(p) for p in files},'input_hash':'deterministic source-defined sine/zero and FLT_MAX probes; source hash retained','conclusion':'Bound/history and symmetry guard repair old preadd overflow witness. Actual 2/4/8 guardband taps enable fast path; observed 4.77e-7 scalar ordered difference means strict exactness is not established. Actual adaptive wrapper compiles. Full wrapper output quality/state matrix remains required before serial speed measurement.','limitations':['No complete consumer audio comparison; no universal exactness claim','Ordered fallback intentionally differs from CMSIS reduction ordering','Probe uses synthetic numeric inputs, no listening/hardware or timing','Runtime full history scan and SIMD shuffles may erase MAC saving','No exception/trap equivalence','Initial unconfigured default C++ include search failed; explicit SDK libc++ include path fixed compiler invocation'],'artifacts':{'runnable':str(H/'run.py'),'private_shared':str(header),'library':str(T/'adaptive.dylib'),'patch':str(H/'dsp-lab.patch')}}
write_json(H/'result.json',result);print(json.dumps({'metrics':metrics,'build_ok':build.returncode==0,'failures':failures}))
