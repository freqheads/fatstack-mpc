from pathlib import Path
import sys, shutil, subprocess, json, difflib
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-071')
BASE=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
STAGE.mkdir(exist_ok=False)
shutil.copytree(BASE,STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','__pycache__','build','*.egg-info','.venv'))
sys.path.insert(0,str(STAGE/'dsp-lab/src'))
from dsp_lab.provenance import sha256,write_json
from dsp_lab.cpp import include_flags
header='''#pragma once
#include <cmath>
namespace dsp_lab { namespace policy_probe {
// Inputs are finite sample scalars; result follows caller compiler policy.
template<class T> inline T multiply_subtract(T a,T b,T c) noexcept { return a*b-c; }
// Volatile forces the diagnostic reference's intermediate rounding.
template<class T> inline T separate_reference(T a,T b,T c) noexcept { volatile T p=a*b; return p-c; }
template<class T> inline T fused_reference(T a,T b,T c) noexcept { return std::fma(a,b,-c); }
}}
'''
doc='''# Compiler contraction witness (private proposal)
API: `dsp_lab::policy_probe::{multiply_subtract,separate_reference,fused_reference}<T>(T a,T b,T c) noexcept`, in `dsp_lab/policy_probe.hpp`.
Diagnostic finite scalar inputs, scalar output in input units multiplied then subtracted.
No allocation, state, reset, ownership transfer, latency or error path; caller owns all values.
`multiply_subtract` deliberately follows the translation unit arithmetic policy;
`separate_reference` rounds its product through a volatile T and `fused_reference`
uses explicit std::fma. Neither fast math nor a particular compiler policy is enabled.
Example: float a=0x1.000002p0f,b=0x1.fffffcp-1f,c=1;
separate yields zero and fused yields -0x1p-46 under IEEE nearest rounding.
This is a sensitivity control, not a consumer equivalence test. Compile and run
examples/cpp_policy_probe.cpp under each recorded consumer policy. Include every
vendor object's separate build recipe when describing whole-stack policy.
'''
example='''#include <cstdio>
#include <dsp_lab/policy_probe.hpp>
__attribute__((noinline)) float expr(float a,float b,float c) {return dsp_lab::policy_probe::multiply_subtract(a,b,c);}
int main(){volatile float a=0x1.000002p0f,b=0x1.fffffcp-1f,c=1.0f;
float x=expr(a,b,c),s=dsp_lab::policy_probe::separate_reference(float(a),float(b),float(c)),f=dsp_lab::policy_probe::fused_reference(float(a),float(b),float(c));
std::printf("{\\"expression\\":%.17g,\\"separate\\":%.17g,\\"explicit_fused\\":%.17g}\\n",double(x),double(s),double(f));
return !(s==0 && f==-0x1p-46f);}
'''
add={'src/dsp_lab/include/dsp_lab/policy_probe.hpp':header,'docs/POLICY_PROBE.md':doc,'examples/cpp_policy_probe.cpp':example}
patch=''
for rel,txt in add.items():
 p=STAGE/'dsp-lab'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(txt)
 patch+=''.join(difflib.unified_diff([],txt.splitlines(True),fromfile='/dev/null',tofile='b/'+rel))
(HERE/'dsp-lab-policy-probe.patch').write_text(patch)
policies={'off':['-ffp-contract=off','-fno-fast-math'],'native_default':[],'fast_contract_control':['-ffp-contract=fast','-fno-fast-math']}
commands=[]
for policy,flags in policies.items():
 for rep in range(2):
  out=STAGE/f'{policy}-{rep}'
  commands.append(["clang++","-std=c++17","-O2",*flags,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',*include_flags(),str(STAGE/'dsp-lab/examples/cpp_policy_probe.cpp'),'-o',str(out)])
write_json(HERE/'LOCK.json',{'objective':'Arithmetic sensitivity and build-policy boundary; not audio fidelity','policies':policies,'commands':commands,'source_hashes':{k:sha256(STAGE/'dsp-lab'/k) for k in add},'patch_sha256':sha256(HERE/'dsp-lab-policy-probe.patch')})
result={'worker':'071','status':'complete','commands':[],'witness':{},'failures':[],'limits':['No plugin rendering, timing, ARM execution, listening, device or production edits.','Compiler witness is a negative control, not proof of plugin differences.','Worker001 output parity is bounded and uses unchanged contraction-off vendor objects.']}
result['compiler']=subprocess.run(['clang++','--version'],capture_output=True,text=True).stdout
for i,cmd in enumerate(commands):
 run=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
 entry={'argv':cmd,'returncode':run.returncode,'stderr':run.stderr}
 if run.returncode:result['failures'].append(entry);result['commands'].append(entry);continue
 run=subprocess.run([cmd[-1]],capture_output=True,text=True,timeout=10)
 entry.update(run_argv=[cmd[-1]],run_returncode=run.returncode,stdout=run.stdout,binary_sha256=sha256(Path(cmd[-1])))
 if run.returncode:result['failures'].append(entry)
 result['commands'].append(entry)
 result['witness'][Path(cmd[-1]).name]=json.loads(run.stdout)
objects=json.load(open(ROOT/'experiments/oversampling-efficiency-round4/agents/001/LOCK.json'))['object_hashes']
result['linked_vendor_objects']={p:{'worker001_sha256':h,'current_sha256':sha256(Path(p)),'matches':h==sha256(Path(p))}for p,h in objects.items()}
result['vendor_recipes']=[]
for p in ['/private/tmp/fatstack-r2-023/objects/build.json','/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json']:
 b=json.load(open(p));result['vendor_recipes'].append({'path':p,'sha256':sha256(Path(p)),'flags':b['flags'],'compiler':b['compiler'],'defines':b['defines'],'commands':b['commands'],'objects':b['objects']})
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/build.py')
lines=sdk.read_text().splitlines()
result['sdk_source']={'path':str(sdk),'sha256':sha256(sdk),'evidence':[{'line':i+1,'text':v}for i,v in enumerate(lines)if any(x in v for x in ['COMMON_FLAGS =','"-std=c++17", "-fPIC"','flags.append("-O0"','"-march=arm','"-fvisibility=hidden"'])],'explicit_contraction_or_fastmath_switch_present':any('ffp-contract' in x or 'fast-math' in x for x in lines)}
parent=json.load(open(ROOT/'experiments/oversampling-efficiency-round4/agents/001/result.json'))
result['worker001_result_sha256']=sha256(ROOT/'experiments/oversampling-efficiency-round4/agents/001/result.json')
result['worker001_summary']=parent.get('summary')
result['same_policy_repeat_exact']={k:result['witness'].get(k+'-0')==result['witness'].get(k+'-1') for k in policies}
result['cross_policy_expression_differs']=result['witness']['off-0']['expression']!=result['witness']['native_default-0']['expression']
result['conclusion']='Wrapper flag changes do not rebuild external object arithmetic. Same-policy controls are mandatory; bounded identical plugin outputs cannot prove universal policy equivalence.'
write_json(HERE/'result.json',result)
print(json.dumps({'witness':result['witness'],'same_policy_repeat_exact':result['same_policy_repeat_exact'],'cross_policy_expression_differs':result['cross_policy_expression_differs'],'failures':len(result['failures'])},indent=2))
