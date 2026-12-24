from pathlib import Path
import subprocess,json,hashlib,datetime
repo=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');out=repo/'experiments/oversampling-efficiency-round4/agents/009';stage=Path('/private/tmp/fatstack-r4-009');hdr=stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_stereo_phase_f32.hpp';contract=stage/'dsp-lab/docs/proposals/stereo-phase-f32.md'
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),'-I/private/tmp/fatstack-r3-post-balanced/src','-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16',str(out/'probe.cpp')]
objs=[Path('/private/tmp/fatstack-r2-023/objects')/x for x in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
commands={policy:base+flags+[str(x) for x in objs]+['-o',str(stage/policy)] for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]}
files=[out/'probe.cpp',hdr,contract,Path('/private/tmp/fatstack-r3-post-balanced/src/GuardbandCoefficients.h')]+objs
lock=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs='160blocks per factor/scenario, factors2/4/8; sizes1/37/64; startup/tails; reset73; sixstereo layouts; deterministicLCGseed9127; changing scalar knee',source_sha256={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in files},commands=commands,scope='kernel/pipeline exactness only; no CPU clock; baseline CMSIS vendor objects unchanged')
(out/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n')
results={}
for policy,cmd in commands.items():
 c=subprocess.run(cmd,text=True,capture_output=True);row=dict(command=cmd,compile_returncode=c.returncode,stderr=c.stderr)
 if c.returncode==0:
  r=subprocess.run([str(stage/policy)],text=True,capture_output=True);row.update(returncode=r.returncode,stdout=r.stdout,stderr_run=r.stderr,binary_sha256=hashlib.sha256((stage/policy).read_bytes()).hexdigest())
  try:row['scalars']=json.loads(r.stdout)
  except ValueError:pass
 results[policy]=row
(out/'measurements.json').write_text(json.dumps(results,indent=2)+'\n')
