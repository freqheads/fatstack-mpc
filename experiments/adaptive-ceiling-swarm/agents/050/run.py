from pathlib import Path
import subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc'); a=r/'experiments/adaptive-ceiling-swarm/agents/050';p=Path('/private/tmp/fatstack-swarm-050');sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
subprocess.run(['python3',str(a/'make.py')],check=True)
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
cmd=['clang++',*flags,str(a/'test.cpp'),'-o',str(p/'test')];build=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(build.stdout+build.stderr)
if build.returncode:print(build.stderr);raise SystemExit(build.returncode)
test=subprocess.run([str(p/'test')],capture_output=True,text=True);print(test.stdout+test.stderr);(a/'evidence.json').write_text(json.dumps({'command':cmd,'test_exit':test.returncode,'stdout':test.stdout,'stderr':test.stderr,'source_sha256':sha256(p/'src/Fatstack.cpp'),'binary_sha256':sha256(p/'test')},indent=2));raise SystemExit(test.returncode)
