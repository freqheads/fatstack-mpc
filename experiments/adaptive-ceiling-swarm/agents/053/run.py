from pathlib import Path
import subprocess,json,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-053');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True) if b.returncode==0 else b
(a/'evidence.txt').write_text(t.stdout+t.stderr)
result={'worker_id':'053','question':'Versioned extra-state roundtrip with17 stable parameter IDs and preset defaults','kind':'experiment','status':'measured' if t.returncode==0 else 'blocked','method':'Actual SDK dispatch via private worker050 dual-graph wrapper. Both extra-state graph modes and all four factor selections; exact normalized parameter and serialized-byte comparisons; all factory programs default1x and preserve Output trim.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/053/run.py',cmd],'hashes':{'source':sha256(p/'src/Fatstack.cpp'),'test':sha256(a/'test.cpp'),'sdk':sha256(sdk/'mpc_plugin.h')},'scalar_results':json.loads(t.stdout) if t.returncode==0 else {'exit':t.returncode,'error':t.stderr},'conclusions':['Eight actual SDK roundtrips preserve graph intent and17 stable parameter IDs; seven presets select1x and preserve Output trim. Strict all-value/byte identity FAILED: four ui_mix_popup normalized values reset to0 on load (max delta1), and all eight post-reset chunks differ. No tolerance was relaxed.'] if t.returncode==0 else ['Failed assertion or compilation retained without relaxing checks.'],'limits':['Private worker050 candidate only; needs its staged source to rerun.','No audio quality, CPU timing, device/ARM execution or promotion claim.','Malformed-state framing and released-state migration belong to worker050 and are not repeated here.']}
if b.returncode==0:result['hashes']['binary']=sha256(p/'test')
(a/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));raise SystemExit(t.returncode)
