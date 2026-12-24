from pathlib import Path
import subprocess,json,hashlib,shutil,difflib,os
H=Path(__file__).resolve().parent; T=Path('/private/tmp/fatstack-r3-084'); S=T/'dsp-lab'
original=Path('/private/tmp/fatstack-r3-balanced-contiguous/dsp-lab')
shutil.copytree(original,S,dirs_exist_ok=True)
CMSIS=Path('/private/tmp/fatstack-r2-cmsis')
base=['-O2','-g','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL']+[f'-I{CMSIS/p}' for p in ['Include','PrivateInclude','ComputeLibrary/Include']]
san=['-fsanitize=address,undefined']; cpp=['-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',f'-I{S}/src/dsp_lab/include']
records=[]
def run(args,expect='success'):
 p=subprocess.run(list(map(str,args)),text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
 r=dict(argv=list(map(str,args)),returncode=p.returncode,stdout=p.stdout,stderr=p.stderr,expect=expect);records.append(r);return r
objects=[]
for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']:
 obj=T/(n+'.o');run(['clang','-std=c11',*base,*san,'-c',CMSIS/'Source/FilteringFunctions'/(n+'.c'),'-o',obj]);objects.append(obj)
for obj in objects:run(['nm','-u',obj])
for src,name in [(H/'bounds.cpp','bounds'),(H.parent/'082/runtime_sparse_contract.cpp','oracle')]:
 dest=S/'examples'/('worker084_'+src.name);dest.write_text(src.read_text());r=run(['clang++',*base,*san,*cpp,dest,*objects,'-o',T/name]);
 if not r['returncode']:run([T/name])
negative=T/'wrong-phase.cpp';negative.write_text((H.parent/'082/runtime_sparse_contract.cpp').read_text().replace('age%factor==0','age%factor==factor-1'))
r=run(['clang++',*base,*san,*cpp,negative,*objects,'-o',T/'wrong-phase'])
if not r['returncode']:run([T/'wrong-phase'],'assertion')
r=run(['clang','-std=c11',*base,*san,H/'vendor_negative.c',*objects,'-o',T/'vendor-negative'])
if not r['returncode']:
 for mode in range(4):run([T/'vendor-negative',str(mode)],'asan')
# Retain private staged example/API contract and a reconstructable proposal patch.
doc=S/'docs/WORKER084_BOUNDS.md';doc.write_text('''# Instrumented bounds probe\n\nRun the worker084 bounds example with all four CMSIS C objects rebuilt using ASan/UBSan and matching ARM_MATH_NEON/LOOPUNROLL definitions. Configure accepts 1..65535 taps, positive maximum count <= UINT32_MAX, dividing stride 1..255; count zero is allowed after configure, malformed pointers/counts are rejected. State-size arithmetic checks do not allocate huge states. reserve changes compatible state extent, so copy rejects unequal extents. Phase is zero at reset. Raw CMSIS state buffers remain caller-owned and must meet the vendor size contract; deliberately undersized buffers are negative controls, not supported inputs. processPrepared requires configured, valid factor-length arrays and matching prepared samples; no checked pointer-length API is promised.\n''')
patch=[]
for f in [S/'examples/worker084_bounds.cpp',S/'examples/worker084_runtime_sparse_contract.cpp',doc]:
 patch.extend(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(S))))
(H/'shared-contract.patch').write_text(''.join(patch))
(H/'raw-commands.json').write_text(json.dumps(records,indent=2)+'\n')
fail=[]
for r in records:
 ok=(r['returncode']==0 if r['expect']=='success' else r['returncode']!=0 and ('AddressSanitizer: heap-buffer-overflow' in r['stderr'] if r['expect']=='asan' else 'Assertion failed' in r['stderr']))
 if not ok:fail.append(r)
paths=[H/'bounds.cpp',H/'vendor_negative.c',H/'run.py',negative,*objects,*T.glob('bounds'),*T.glob('oracle'),*T.glob('vendor-negative'),*T.glob('wrong-phase'),*CMSIS.glob('Source/FilteringFunctions/arm_fir*f32.c'),*S.glob('src/dsp_lab/include/dsp_lab/runtime*.hpp')]
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
result=dict(worker_id='084',question='Shared bad counts, phase/state contracts and actual vendor C sanitizer instrumentation',kind='vendor_instrumented_bounds_and_contract_negatives',status='pass_with_explicit_contract_limits' if not fail else 'failed',method='Offline rebuild four vendor C objects with ASan/UBSan, nm undefined instrumentation symbols, wrapper guard tests and full prior dyadic oracle, four raw vendor undersized-state negatives and phase assertion negative',commands='raw-commands.json',source_binary_input_shared_dependency_hashes=hashes,scalar_metrics=dict(vendor_objects_rebuilt=4,vendor_state_negatives=4,unexpected_failures=len(fail),runs=len(records)),full_failures=fail,expected_failures=[r for r in records if r['expect']!='success'],conclusion='See README.md; sanitizer scope includes newly rebuilt vendor objects and wrapper examples, not parent binaries.',limitations=['No complete plugin instrumented run, CPU timing, hardware, listening or production qualification.','processPrepared raw pointer lengths and configure-before-push are caller preconditions, not guarded rejection APIs.','No huge allocation attempted: stateSize UINT32 bound is arithmetic-only on 64-bit host.','No claim of atomic state rollback after failed configure or arbitrary misuse safety.'],runnable_artifact_path=str(T/'bounds'),shared_stage=str(S))
(H/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'runs':len(records),'unexpected':len(fail),'stdout':[r['stdout'] for r in records if r['stdout'] and r['argv'][0]!='nm']}))
