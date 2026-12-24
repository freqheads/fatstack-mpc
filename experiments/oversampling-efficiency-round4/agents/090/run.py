from pathlib import Path
import shutil,subprocess,json,hashlib,difflib
root=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-090');stage.mkdir(exist_ok=False)
parent=Path('/private/tmp/fatstack-r4-planned-history/dsp-lab');tree=stage/'dsp-lab';shutil.copytree(parent,tree)
header=tree/'src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp';original=header.read_text()
shutil.copy2(root/'probe.cpp',tree/'tests/state_copy_collision_probe.cpp')
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP');obj=Path('/private/tmp/fatstack-r2-023/objects')
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(tree/'src/dsp_lab/include'),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DDISABLEFLOAT16']
objects=[str(obj/x) for x in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
rows=[]
for variant in ['exact','collision-mutant']:
 if variant=='collision-mutant':
  header.write_text(original.replace('std::memcmp(p->coefficients.data(),c.data(),c.size()*sizeof(float))==0','true /* deliberately forged constant-hash acceptance */'))
 for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]:
  binary=stage/(variant+'-'+policy);cmd=base+[str(tree/'tests/state_copy_collision_probe.cpp')]+objects+flags+['-o',str(binary)]
  p=subprocess.run(cmd,text=True,capture_output=True);r=dict(variant=variant,policy=policy,command=cmd,compile_exit=p.returncode,compile_stderr=p.stderr)
  if p.returncode==0:
   q=subprocess.run([str(binary)],capture_output=True,text=True);r.update(run_exit=q.returncode,stdout=q.stdout,stderr=q.stderr,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
  rows.append(r)
header.write_text(original)
forge=tree/'tests/forge_private_token.cpp';forge.write_text('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\nint main(){dsp_lab::runtime::CmsisFirF32 a,b; a.plan_=b.plan_;}\n')
cmd=base+['-c',str(forge),'-o',str(stage/'forge.o')];p=subprocess.run(cmd,text=True,capture_output=True);rows.append(dict(variant='public-token-forgery',command=cmd,compile_exit=p.returncode,stderr=p.stderr))
(root/'runs.json').write_text(json.dumps(rows,indent=2)+'\n')
(root/'header.snapshot.hpp').write_text(original)
doc='''# State-copy identity collision negative controls\n\nCompatibility is an internal shared live immutable-plan identity, interned by exact coefficient bytes, maximum, stride and allocated state extent. It is not a hash, serialized integer, coefficient-storage pointer, approximate sum or user-issued token. Signed zero is distinct. The public API cannot assign the private plan. This is a functional contract, not protection against arbitrary memory corruption, ODR violations or private-member access. Do not compare saved raw addresses across object lifetimes. Shared ownership keeps a matching plan alive; expired weak registry entries are pruned at configure.\n\nThe live-prefix copy validates compatibility before copying all numTaps-1 words; it never authorizes a partial/tap-subset match. Incompatible destinations remain unchanged. Scratch exclusion is qualified only for the declared CMSIS scalar/NEON backend; MVE retains full-state copying. No concurrent process/configure/reset/copy is supported.\n\nRun tests/state_copy_collision_probe.cpp with the pinned CMSIS FIR/decimator objects and include paths. The constant-match mutant intentionally removes byte equality to prove rejection checks detect same-dimension collisions. forge_private_token.cpp must fail to compile. Neither control changes the public API. Native scalar evidence does not qualify ARM execution, allocation faults, arbitrary future backend layouts, CPU or full-plugin fidelity.\n'''
(tree/'docs/STATE_COPY_COLLISION_CONTRACT.md').write_text(doc)
patch=''
for path,text in [('tests/state_copy_collision_probe.cpp',(root/'probe.cpp').read_text()),('tests/forge_private_token.cpp',forge.read_text()),('docs/STATE_COPY_COLLISION_CONTRACT.md',doc)]:
 patch+=''.join(difflib.unified_diff([],text.splitlines(True),fromfile='/dev/null',tofile='b/'+path))
(root/'dsp-lab.patch').write_text(patch)
files=[header,tree/'tests/state_copy_collision_probe.cpp',forge,tree/'docs/STATE_COPY_COLLISION_CONTRACT.md']+[Path(x) for x in objects]
(root/'LOCK.json').write_text(json.dumps({'parent':str(parent),'files':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}},indent=2)+'\n')
print(json.dumps(rows,indent=2))
