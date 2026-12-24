from pathlib import Path
import subprocess,json,hashlib,datetime
agent=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-058')
inc=stage/'dsp-lab/src/dsp_lab/include'
header=inc/'dsp_lab/runtime_frame_activity_cache.hpp'
contract=stage/'dsp-lab/docs/proposals/frame-activity-cache.md'
objects=Path('/private/tmp/fatstack-r2-023/objects')
obj=[objects/(n+'.o') for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
files=[agent/'probe-complete.cpp',agent/'run.py',header,contract,*sorted((stage/'baseline-src').glob('*.h')),*obj]
(agent/'LOCK-complete.json').write_text(json.dumps({'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'inputs':'probe.cpp complete1027frame stereo FIR outputs; callbacks1/37/128/511;32frame metadata history; stale/reset/pending misses; exact flags/gain; negative activity gating;087 scalar witness; no fitted scores','scope':'FIR postgain stage, not full plugin; unchanged CMSIS vendor objects'},indent=2)+'\n')
runs=[]
for name,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
 cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
 cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(stage/'baseline-src'),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16',*flags,str(agent/'probe-complete.cpp'),*map(str,obj),'-o',str(stage/(name+'-complete'))]
 r=subprocess.run(cmd,capture_output=True,text=True);row={'policy':name,'command':cmd,'compile_exit':r.returncode,'stderr':r.stderr}
 if not r.returncode:
  q=subprocess.run([str(stage/(name+'-complete'))],capture_output=True,text=True);row.update(exit=q.returncode,stdout=q.stdout,probe=json.loads(q.stdout),binary_sha256=hashlib.sha256((stage/(name+'-complete')).read_bytes()).hexdigest())
 runs.append(row)
(agent/'runs-complete.json').write_text(json.dumps(runs,indent=2)+'\n')
print(json.dumps(runs,indent=2))
