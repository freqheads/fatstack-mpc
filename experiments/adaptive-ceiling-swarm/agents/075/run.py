from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');a=r/'experiments/adaptive-ceiling-swarm/agents/075';p=Path('/private/tmp/fatstack-swarm-075');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
if b.returncode:raise RuntimeError(b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True);(a/'evidence.json').write_text(t.stdout); print(t.stdout,t.stderr)
raise SystemExit(t.returncode)
