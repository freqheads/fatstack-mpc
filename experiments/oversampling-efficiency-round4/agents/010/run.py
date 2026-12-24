from pathlib import Path
import subprocess,json,hashlib,datetime,difflib
A=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r4-010');H=T/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp'
O=A
if (A/'runs.json').exists():
 O=T/('replay-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%f'));O.mkdir()
files=[A/'probe.cpp',A/'PLAN.json',H,T/'control.hpp']
(O/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}),indent=2)+'\n')
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(T/'dsp-lab/src/dsp_lab/include'),'-I'+str(T/'dsp-lab/src/dsp_lab/include/dsp_lab')]+['-I'+str(cmsis/p) for p in ['Include','PrivateInclude','ComputeLibrary/Include']]+['-DARM_MATH_NEON','-DDISABLEFLOAT16',str(A/'probe.cpp')]+[str(Path('/private/tmp/fatstack-r2-023/objects')/(n+'.o')) for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
runs=[]
for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]:
 cmd=base+flags+['-o',str(T/('probe-'+policy))];p=subprocess.run(cmd,capture_output=True,text=True);r=dict(policy=policy,command=cmd,compile_exit=p.returncode,stderr=p.stderr)
 if p.returncode==0:
  q=subprocess.run([str(T/('probe-'+policy))],capture_output=True,text=True);r.update(run_exit=q.returncode,stdout=q.stdout,run_stderr=q.stderr,binary_sha256=hashlib.sha256((T/('probe-'+policy)).read_bytes()).hexdigest());r['scalars']=json.loads(q.stdout)
 runs.append(r)
(O/'runs.json').write_text(json.dumps(runs,indent=2)+'\n')
print(json.dumps(runs,indent=2))
