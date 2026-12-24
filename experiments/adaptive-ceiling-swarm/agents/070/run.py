from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-070');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
h=p/'src/LimiterIsland.h';src=h.read_text()
for needle, insert in [('void automatic(const double* left,const double* right,const float* knees,int count) {','if(audit)++entries;'),('double peak=0;float knee=1;','if(audit)++scans;'),('void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {','if(audit)++renders;')]:
 assert src.count(needle)==1
 src=src.replace(needle,needle+'\n'+insert)
h.write_text(src)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
if b.returncode:raise RuntimeError(b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True);print(t.stdout,t.stderr)
result={'worker_id':'070','question':'Explicit1x disables detector scan/adaptation and preserves released audio exactly','kind':'experiment','status':'implemented_and_tested' if t.returncode==0 else 'blocked','method':'Instrument private worker050 SDK source at automatic entry, after zero-ceiling guard before detector scan, and every FIR render. Compare explicit1x against released binary at four rates/four callbacks including silence, hot input and Color automation. Additionally audit immediate8x-to1x change. No timings.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/070/run.py',cmd],'hashes':{'input_LimiterIsland.h':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_LimiterIsland.h':sha256(h),'Fatstack.cpp':sha256(p/'src/Fatstack.cpp'),'test.cpp':sha256(a/'test.cpp'),'binary':sha256(p/'test')},'scalar_results':json.loads(t.stdout) if t.returncode==0 else {'exit':t.returncode,'stdout':t.stdout,'stderr':t.stderr},'conclusions':['Explicit1x performs no detector scans or FIR renders, including immediate8x-to1x changes; cold1x output is word-exact to released cohort. automatic() is still entered and early-returns; detector call overhead is not eliminated.'] if t.returncode==0 else [],'limits':['Private experimental SDK candidate, not shipped behavior.','Exact comparison covers cold explicit1x only; inherited8x-to1x checks activity only, not released waveform parity. Detector function still called; no zero-overhead claim.','Finite host cohort only; no CPU, hardware, perceptual or waveform fidelity claim.','Requires existing worker050 staged source; no shared source changed.']}
(a/'result.json').write_text(json.dumps(result,indent=2));raise SystemExit(t.returncode)
