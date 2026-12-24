from pathlib import Path
import subprocess,json,hashlib,datetime
agent=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-014')
inc=stage/'dsp-lab/src/dsp_lab/include'
header=inc/'dsp_lab/runtime_stereo_native_block.hpp'
contract=stage/'dsp-lab/docs/proposals/stereo-native-block.md'
files=[agent/'probe.cpp',agent/'run.py',header,contract,*sorted((stage/'baseline-src').glob('*.h'))]
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'inputs':'Frozen probe.cpp enumerated values;32771frames;4flagpairs4callbacks1/37/128/511;no captures/fit/trim;source locked before compilation or outputs','scope':'standalone two-lane exact-word arithmetic;not wrapper/cache'}
(agent/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n')
runs=[]
for name,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
 cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(stage/'baseline-src'),*flags,str(agent/'probe.cpp'),'-o',str(stage/name)]
 r=subprocess.run(cmd,capture_output=True,text=True);row={'policy':name,'command':cmd,'compile_exit':r.returncode,'stderr':r.stderr}
 if not r.returncode:
  q=subprocess.run([str(stage/name)],capture_output=True,text=True);row.update(exit=q.returncode,stdout=q.stdout,probe=json.loads(q.stdout),binary_sha256=hashlib.sha256((stage/name).read_bytes()).hexdigest())
 runs.append(row)
(agent/'runs.json').write_text(json.dumps(runs,indent=2)+'\n')
