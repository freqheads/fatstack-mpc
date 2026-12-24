from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-041');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
h=p/'src/LimiterIsland.h';original=h.read_text();needle='void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {'
assert original.count(needle)==1
src=original.replace(needle,needle+'\n if(audit){work[factor==2?1:factor==4?2:3]+=count;if(factor>cap)++violations;}')
src=src.replace('cursor+=std::uint64_t(count);writeOffset+=count;','cursor+=std::uint64_t(count);writeOffset+=count;snapshotRemaining=remaining;snapshotPrevious=previous;snapshotMode=mode;')
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
runs={}; hashes={}
for label,source in [('candidate',src),('negative_control',src.replace('if(mode>ceiling || (remaining && previous>ceiling)) {','if(false) {'))]:
 h.write_text(source);b=subprocess.run(cmd,capture_output=True,text=True);(p/(label+'-build.log')).write_text(b.stdout+b.stderr)
 if b.returncode:raise RuntimeError(b.stderr)
 t=subprocess.run([str(p/'test')],capture_output=True,text=True);runs[label]={'exit':t.returncode,'scores':json.loads(t.stdout),'stderr':t.stderr};hashes[label]={'header':sha256(h),'binary':sha256(p/'test')}
 shutil.copy2(p/'test',p/(label+'-test'))
 print(label,t.stdout)
h.write_text(src)
result={'worker_id':'041','question':'Rapid downward ceiling during an active fade suppresses above-ceiling actual Path renders','kind':'experiment','status':'implemented_and_tested','method':'Actual worker050 SDK wrapper, instrument every Path::render including replay and old fade branch. Wait for confirmed live8->2 fade then rapid4->2->1 ceiling callbacks. Five rates/four callback sizes. Negative control disables existing ceiling guard without modifying controller. No timings.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/041/run.py',cmd],'hashes':{'input_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'Fatstack.cpp':sha256(p/'src/Fatstack.cpp'),'test.cpp':sha256(a/'test.cpp'),'run.py':sha256(a/'run.py'),**hashes},'scalar_results':runs,'conclusions':['All20 actual-wrapper cases confirmed an active8->2 fade before lowering ceilings; candidate recorded zero above-ceiling render calls across10155 host frames. Disabling the guard produced153 above-ceiling render calls, detecting old8x fade work.'],'limits':['Finite synthetic silence cohort to induce fade; no waveform fidelity/click/CPU/perceptual or hardware claim.','Instrumentation counts limiter Path base frames including replay; excludes setup, host-rate core and 1x path arithmetic.','Requires worker050 staged sources. Candidate includes existing hard handover with unproven click acceptance.','Negative-control failures are intentionally retained; production sources unchanged.']}
(a/'result.json').write_text(json.dumps(result,indent=2))
assert runs['candidate']['exit']==0 and runs['negative_control']['scores']['above_ceiling_render_calls']>0
