from pathlib import Path
import subprocess,json,hashlib,datetime
agent=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-015')
inc=stage/'dsp-lab/src/dsp_lab/include'
header=inc/'dsp_lab/runtime_fir_postgain_block.hpp'
contract=stage/'dsp-lab/docs/proposals/fir-postgain-block.md'
objects=Path('/private/tmp/fatstack-r2-023/objects')
obj=[objects/(n+'.o') for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
files=[agent/'probe.cpp',agent/'run.py',header,contract,*sorted((stage/'baseline-src').glob('*.h')),*obj]
(agent/'LOCK.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'inputs':'probe.cpp four scenarios, four gain timelines, callbacks1/37/128/511; complete4099frame stereo spans; real8xguardband CMSIS impulse tails plus explicit edge/nonfinite values; no fitted or trimmed scores','scope':'FIR postgain stage, not full plugin; unchanged CMSIS vendor objects'},indent=2)+'\n')
runs=[]
for name,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
 cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
 cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(stage/'baseline-src'),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16',*flags,str(agent/'probe.cpp'),*map(str,obj),'-o',str(stage/name)]
 r=subprocess.run(cmd,capture_output=True,text=True);row={'policy':name,'command':cmd,'compile_exit':r.returncode,'stderr':r.stderr}
 if not r.returncode:
  q=subprocess.run([str(stage/name)],capture_output=True,text=True);row.update(exit=q.returncode,stdout=q.stdout,probe=json.loads(q.stdout),binary_sha256=hashlib.sha256((stage/name).read_bytes()).hexdigest())
 runs.append(row)
(agent/'runs.json').write_text(json.dumps(runs,indent=2)+'\n')
print(json.dumps(runs,indent=2))
