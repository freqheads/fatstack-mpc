from pathlib import Path
import subprocess,json,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-056');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True) if b.returncode==0 else b
(a/'evidence.txt').write_text(t.stdout+t.stderr)
result={'worker_id':'056','question':'Output preservation and Mix/AutoGain restore under adaptive ceiling state','kind':'experiment','status':'measured' if t.returncode==0 else 'blocked','method':'Actual SDK save/load and factory program hooks in private worker050 dual wrapper; 2 graph modes x4 ceilings x3 Output x3 Mix x2 AutoGain; exact normalized readbacks before/after reset through actual SDK reset.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/056/run.py',cmd],'hashes':{'source':sha256(p/'src/Fatstack.cpp'),'test':sha256(a/'test.cpp'),'runner':sha256(a/'run.py'),'sdk':sha256(sdk/'mpc_plugin.h')},'scalar_results':json.loads(t.stdout) if t.returncode==0 else {'exit':t.returncode,'error':t.stderr},'conclusions':['144 actual SDK save/load/reset combinations preserve Output, Mix, AutoGain and graph intent; factory programs preserve Output. Popup reset and chunk byte differences remain recorded separately; this is not full-chunk identity.'] if t.returncode==0 else ['Failed assertion or compilation retained without relaxing checks.'],'limits':['Private worker050 candidate only; needs its staged source to rerun.','Readback/state-hook test only: no audio render or private smoothing-state inspection; no quality, CPU, device/ARM or promotion claim.','Malformed-state framing and released-state migration belong to worker050 and are not repeated here.']}
if b.returncode==0:result['hashes']['binary']=sha256(p/'test')
(a/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));raise SystemExit(t.returncode)
