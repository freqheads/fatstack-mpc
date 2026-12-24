"""Bounded classification checks only; no timing or environment modification."""
from pathlib import Path
import hashlib, json, subprocess
root=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-042')
include=root/'private-dsp-lab/src/dsp_lab/include'
sources=[root/'probe.cpp',include/'dsp_lab/runtime_witness_classes.hpp',root/'private-dsp-lab/API.md',root/'run.py']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
lock={str(p.relative_to(root)):sha(p) for p in sources}
(root/'source-lock.json').write_text(json.dumps({'phase':'before retained rerun outputs','files':lock},indent=2)+'\n')
commands=[]; records=[]
for policy, flags in [('contraction_off',['-fno-fast-math','-ffp-contract=off']),('native_compiler_default',[])]:
    exe=stage/('probe-'+policy)
    cmd=['clang++','-std=c++17','-O2',*flags,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(include),str(root/'probe.cpp'),'-o',str(exe)]
    commands.append(cmd); subprocess.run(cmd,check=True)
    commands.append([str(exe)])
    output=subprocess.check_output([str(exe)])
    records.append({'build_policy':policy,'binary_sha256':sha(exe),'stdout_sha256':hashlib.sha256(output).hexdigest(),'scalars':json.loads(output)})
patch=[]
for rel in ['src/dsp_lab/include/dsp_lab/runtime_witness_classes.hpp','API.md']:
    p=root/'private-dsp-lab'/rel
    lines=p.read_text().splitlines()
    patch.extend(['--- /dev/null','+++ b/'+rel,'@@ -0,0 +1,%d @@'%len(lines),*('+'+s for s in lines)])
(root/'private-dsp-lab.patch').write_text('\n'.join(patch)+'\n')
result={'worker_id':'042','status':'complete_bounded_private_proposal','question':'Subnormal-safe witness classification preserving denormal semantics','baseline':'180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9','shared_source_commit':'a88aeb1fca6d05d12e6ce8818a9e3cb279d9127a','commands':commands,'source_lock':lock,'records':records,'failures_retained':['Initial native compiler attempts failed because cstdint was not found; explicit SDK libc++ include repaired compilation. Initial attempted executions had no binary.','No FTZ/DAZ-on process observed or modified; x86 branch unexecuted.'],'negative_controls':['All four positive/negative minimum/maximum subnormal encodings fall back','Both signed infinity encodings, qNaN signs, sNaN and negative zero fall back','Environment mismatch, unknown environment, arithmetic-policy mismatch fall back','Zero, subnormal, NaN, infinity and negative bounds fall back'],'limits':['Only standalone ARM64 classification/arithmetic checks, not production process capture','Original corrected CMSIS baseline is unchanged; no plugin path modified or rebuilt','The SDK-default recipe is not executed: second binary uses native compiler defaults only','WitnessArithmetic is an explicit caller declaration; probe tests token mismatch, not compiled expression equivalence','No changes to FP environment; current process only','No clocks, CPU result, hardware acceptance, listening result or promotion','No full-core tail/reset/filter proof; true is necessary classification only','No audio or dense arrays retained'],'private_patch_sha256':sha(root/'private-dsp-lab.patch'),'no_jobs':True}
(root/'result.json').write_text(json.dumps(result,indent=2)+'\n')
