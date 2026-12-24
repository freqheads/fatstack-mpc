from pathlib import Path
import subprocess,json,hashlib,difflib,datetime
root=Path(__file__).resolve().parent;stage=Path('/private/tmp/fatstack-r4-008');inc=stage/'dsp-lab/src/dsp_lab/include';cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP');obj=Path('/private/tmp/fatstack-r2-023/objects')
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DDISABLEFLOAT16',str(root/'probe.cpp')]+[str(obj/x) for x in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
results=[]
for name,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]:
 cmd=base+flags+['-o',str(stage/('probe-'+name))];r=subprocess.run(cmd,capture_output=True,text=True);row=dict(policy=name,command=cmd,compile_exit=r.returncode,stderr=r.stderr)
 if r.returncode==0:
  q=subprocess.run([str(stage/('probe-'+name))],capture_output=True,text=True);row.update(run_exit=q.returncode,stdout=q.stdout)
 results.append(row)
(root/'runs.json').write_text(json.dumps(results,indent=2)+'\n')
h=inc/'dsp_lab/runtime_cmsis_fir_f32.hpp';(root/'runtime_cmsis_fir_f32.hpp').write_bytes(h.read_bytes())
(root/'dsp-lab.patch').write_text(''.join(difflib.unified_diff((root/'baseline-runtime_cmsis_fir_f32.hpp').read_text().splitlines(True),h.read_text().splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp')))
