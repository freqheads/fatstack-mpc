from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-026');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
h=p/'src/LimiterIsland.h';src=h.read_text();needle='void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {'
assert src.count(needle)==1
h.write_text(src.replace(needle,needle+'\n            if(audit){work[factor==2?1:factor==4?2:3]+=count;if(factor>2)++violations;}'))
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
if b.returncode:raise RuntimeError(b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True);print(t.stdout,t.stderr)
result={'worker_id':'026','question':'Actual A2 ceiling never exceeds2 under cold/wake/unsafe including fade branches and replay','kind':'experiment','status':'implemented_and_tested' if t.returncode==0 else 'blocked','method':'Copy actual SDK worker050 candidate privately; instrument every Path::render invocation including warm replay and concurrent fade previous branch. Four rates, four callbacks, cold and inherited8x state; 250ms silence, alternating hot synthetic input and hot reset. Audit begins immediately after selecting A2. No CPU timings.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/026/run.py',cmd],'hashes':{'input_LimiterIsland.h':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_LimiterIsland.h':sha256(h),'Fatstack.cpp':sha256(p/'src/Fatstack.cpp'),'test.cpp':sha256(a/'test.cpp'),'binary':sha256(p/'test')},'scalar_results':json.loads(t.stdout) if t.returncode==0 else {'exit':t.returncode,'stdout':t.stdout,'stderr':t.stderr},'conclusions':['Actual limiter FIR render and replay work stayed at2x under selected2x ceiling across tested cold, prior8x, silence/wake, hot input and reset cases.'] if t.returncode==0 else [],'limits':['Private experimental SDK candidate, not shipped behavior.','Path render counts cover limiter island including fade and replay, not core arithmetic or setup coefficient construction.','Finite host cohort only; no CPU, hardware, perceptual or waveform fidelity claim.','Requires existing worker050 staged source; no shared source changed.']}
(a/'result.json').write_text(json.dumps(result,indent=2));raise SystemExit(t.returncode)
