from pathlib import Path
import subprocess,json,hashlib,shutil,difflib
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r3-082/dsp-lab')
SOURCE=Path('/private/tmp/fatstack-r3-balanced-contiguous/dsp-lab')
TMP=STAGE.parent
INC=STAGE/'src/dsp_lab/include'
CMSIS=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
FLAGS=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL',f'-I{INC}']+[f'-I{CMSIS/p}' for p in ['Include','PrivateInclude','ComputeLibrary/Include']]
OBJECTS=[str(Path('/private/tmp/fatstack-r2-023/objects')/(n+'.o')) for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
records=[]
def run(argv):
 p=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 record={'argv':list(map(str,argv)),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr};records.append(record);return record
headers=['runtime_monotonic_window.hpp','runtime_sparse_event_decimator.hpp','runtime_bounded_sparse_composition.hpp','runtime_fir_f32.hpp','runtime_cmsis_fir_f32.hpp','runtime_tanh_lut.hpp','runtime_softclip_block.hpp','runtime_hermite_tanh_block.hpp']
for h in headers:
 p=TMP/(h+'.cpp');p.write_text(f'#include <dsp_lab/{h}>\nint main(){{}}\n')
 run(['clang++',*FLAGS,'-fsyntax-only',p])
example=STAGE/'examples/runtime_sparse_contract.cpp'
for sanitizer in [False,True]:
 out=TMP/('example-sanitized' if sanitizer else 'example')
 extra=['-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitizer else []
 r=run(['clang++',*FLAGS,*extra,example,*OBJECTS,'-o',out])
 if not r['returncode']:run([out])
# Existing window oracle independently exercises 81-frame extrema and resets.
r=run(['clang++',*FLAGS,STAGE/'tests/cpp/monotonic_window_test.cpp','-o',TMP/'window'])
if not r['returncode']:run([TMP/'window'])
# Include a deliberate phase-convention negative control against the executable example.
negative=TMP/'wrong-phase.cpp'
negative.write_text(example.read_text().replace('age%factor==0','age%factor==factor-1'))
r=run(['clang++',*FLAGS,negative,*OBJECTS,'-o',TMP/'negative'])
if not r['returncode']:run([TMP/'negative'])
expected_negative=len(records)-1
failures=[r for i,r in enumerate(records) if r['returncode'] and i!=expected_negative]
hashpaths=[*map(lambda h:INC/'dsp_lab'/h,headers),example,*map(Path,OBJECTS),TMP/'example',TMP/'example-sanitized',TMP/'window',negative,Path(__file__)]
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in hashpaths if p.exists()}
report={'worker_id':'082','question':'Audit generic API units, arithmetic, ownership, allocation/reset/latency and executable examples, focused on BALANCED window and contiguous sparse APIs','kind':'standalone_api_contract_audit','status':'pass_with_documentation_limits' if not failures else 'failed','method':'First-include standalone compilation, independent exact dyadic convolution, declared two-base-frame impulse delay, completed-batch state copies, reset, allocation interception, ASan/UBSan, phase negative control; no CPU timing','commands':records,'source_binary_input_shared_dependency_hashes':hashes,'scalar_metrics':{'standalone_headers':len(headers),'unexpected_failures':len(failures),'negative_control_returncode':records[expected_negative]['returncode']},'full_failures':failures,'expected_failures':[records[expected_negative]],'conclusion':'See README.md for contract findings and limits. No production/shared checkout edited.','limitations':['Finite dyadic tests do not establish arbitrary floating-point bit equality or complete-consumer fidelity.','Precompiled CMSIS objects are uninstrumented.','No timing, hardware, listening, packaging or patch-reconstruction claim.','No complete Python suite/package build: parent083 owns package audit; changes are private docs/example only.'],'runnable_artifact_path':str(example)}
(HERE/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'unexpected_failures':len(failures),'runs':len(records),'stdout':[r['stdout'] for r in records if r['stdout']]}))
