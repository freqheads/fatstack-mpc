import json,subprocess,shutil,difflib
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; T=Path('/private/tmp/fatstack-r4-047'); R=A.parents[3]
base=Path('/private/tmp/fatstack-r3-post-balanced')
shared=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
# Private actual source tree, never mutate shared checkout.
shutil.copytree(shared,T/'dsp-lab',dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','__pycache__','.venv','build','dist'))
shutil.copy2(base/'src/GuardbandCoefficients.h',T/'GuardbandCoefficients.h')
header=T/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_paired_load_fir.hpp'
header.write_text('''#pragma once
#include <cstddef>
namespace dsp_lab { namespace runtime {
// Scratch length >= count; disjoint from input/coefficients; newest first.
// Pair mirrored sample loads, then preserve ascending multiply/add order.
inline float pairedLoadFir(const float* x,const float* c,float* scratch,std::size_t count) noexcept {
 for(std::size_t i=0;i<count/2;++i){const float a=x[i],b=x[count-1-i];scratch[i]=a;scratch[count-1-i]=b;}
 if(count%2)scratch[count/2]=x[count/2];
 float y=0;for(std::size_t i=0;i<count;++i)y+=scratch[i]*c[i];return y;
}
}}
''')
doc=T/'dsp-lab/docs/PAIRED_LOAD_FIR.md';doc.write_text('''# Private paired-load FIR proposal\n`float pairedLoadFir(const float* x, const float* c, float* scratch, size_t count) noexcept`\nInputs are count newest-first Float32 samples and coefficients. Caller provides disjoint writable scratch of count floats. Count zero accepts null pointers and returns +0; nonzero requires valid pointers. No allocation, state, reset, latency or validation occurs. Caller owns streaming histories, coefficients and exception/nonfinite policy. Every multiplication and ascending accumulation remains; mirrored loads do not exploit coefficient symmetry algebraically. Contraction follows caller flags. No speed benefit or full-consumer parity claimed.\nRunnable contract: worker047 probe compiles this header and compares to a same-policy ordered control; includes finite rounding and FLT_MAX overflow negative controls.\n''')
shutil.copy2(A/'probe.cpp',T/'probe.cpp')
files=[A/'probe.cpp',A/'run.py',header,doc,T/'GuardbandCoefficients.h']
lock={str(p):sha256(p) for p in files};write_json(A/'LOCK.json',{'sources':lock,'plan':'2/4/8 actual corrected taps; 4096 complete startup/active/tail windows, original sine witness plus FLT_MAX; off and SDK-default same-policy controls; no clocks','old_evidence':str(R/'experiments/oversampling-fidelity-round3/agents/037/result.json')})
commands=[];rows=[];fail=[]
for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdk-default',[])]:
 out=T/('probe-'+policy);c=['clang++','-std=c++17','-O2',*flags,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(header.parents[1]),'-I'+str(T),str(T/'probe.cpp'),'-o',str(out)];commands.append(c)
 p=subprocess.run(c,capture_output=True,text=True)
 if p.returncode:fail.append({'command':c,'stderr':p.stderr});continue
 commands.append([str(out)]);p=subprocess.run([str(out)],capture_output=True,text=True)
 if p.returncode:fail.append({'command':[str(out)],'stderr':p.stderr});continue
 rows.append({'policy':policy,'binary_sha256':sha256(out),**json.loads(p.stdout)})
patch=''
for p in [header,doc]:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(T/'dsp-lab'))))
(A/'dsp-lab.patch').write_text(patch)
write_json(A/'result.json',{'worker_id':'047','status':'bounded_probe_complete_no_promotion','question':'First-stage symmetric FIR paired evaluation rounding falsification','changed_mechanism':'Mirrored paired sample loads into scratch, followed by unchanged original ascending MAC order. No symmetric preadd.','source_hashes':lock,'commands':commands,'scalar_results':rows,'execution_failures':fail,'old_failures_retained':{'round3_037_peak':4.76837158203125e-7,'overflow':'(FLT_MAX+FLT_MAX)*.25 is infinite; ordered .25*FLT_MAX+.25*FLT_MAX finite','full_consumer':'8k Color, 44.1k startup and HF response remain unresolved and untested here'},'conclusion':'Paired load scheduling is a distinct bounded candidate, not the failed symmetric pre-add mechanism. Exactness only within compiled scalar cohort; no MAC reduction or CPU claim. Reject re-running unchanged preadd mechanism as transparent optimization.','limitations':['Kernel only; no production/CMSIS replacement or complete-consumer evidence.','Full-stage symmetric taps tested; polyphase decomposition and CMSIS reduction order not established.','No CPU timing, listening, hardware, fidelity over1x, state/latency qualification.','Scratch traffic may cost more; all taps/multiplications remain.','No source changes outside owned artifacts/private tree.'],'artifacts':{'private_dsp_lab':str(T/'dsp-lab'),'patch':str(A/'dsp-lab.patch'),'lock':str(A/'LOCK.json')},'heavy_jobs_stopped':True})
print(json.dumps(rows))
