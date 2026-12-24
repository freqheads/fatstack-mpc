from pathlib import Path
import shutil, subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-076');P.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',P/'src',dirs_exist_ok=True)
h=P/'src/LimiterIsland.h';original=h.read_text()
s=original.replace('void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {','void render(const std::array<Frame,128>& history,std::uint64_t start,int count) { if(audit){work[factor==2?1:factor==4?2:3]+=count;replayWork+=inWarm?count:0;fadeWork+=inFade?count:0;if(factor>cap)++violations;}')
s=s.replace('path.render(history,first,int(cursor-first));','inWarm=true;path.render(history,first,int(cursor-first));inWarm=false;')
s=s.replace('if(remaining&&previous&&previous!=mode)paths[std::size_t(previous-1)].render(history,cursor,count);','if(remaining&&previous&&previous!=mode){inFade=true;paths[std::size_t(previous-1)].render(history,cursor,count);inFade=false;}')
s=s.replace('cursor+=std::uint64_t(count);writeOffset+=count;','cursor+=std::uint64_t(count);writeOffset+=count;snapshotRemaining=remaining;snapshotPrevious=previous;snapshotMode=mode;')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
runs={};hashes={}
for label,source in [('candidate',s),('guard_disabled',s.replace('if(mode>ceiling || (remaining && previous>ceiling)) {','if(false) {'))]:
 h.write_text(source);subprocess.run(cmd,check=True,capture_output=True);r=subprocess.run([str(P/'test')],check=True,capture_output=True,text=True);runs[label]=json.loads(r.stdout);hashes[label]={'header':sha256(h),'binary':sha256(P/'test')};shutil.copy2(P/'test',P/label)
h.write_text(s)
result=dict(worker_id='076',question='Validate no above-ceiling computation, including replay and fading branches',kind='replication',status='implemented_and_tested',method='Actual050 SDK staged source;041/074 Path::render instrumentation expanded to label replay and previous-fade branch.20 rate/block cases begin inside confirmed8->2 fade. Independent72-callback sawtooth2/8/4/1/8/2/4/8/1/4/2/1 schedule alternates synthetic silence and nonmusical sine. Cap set before setter to include setter warm/replay. Negative control disables ceiling guard. No timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'source_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'test.cpp':sha256(A/'test.cpp'),'run.py':sha256(A/'run.py'),**hashes},scalar_results={'rates':[8000,44100,48000,96000,192000],'blocks':[1,37,128,511],'schedule_factors':[2,8,4,1,8,2,4,8,1,4,2,1],'repeats':6,**runs},conclusions=['Actual path computations obey ceiling in this bounded independently scheduled replication; negative control establishes old fade work is detected.'],limits=['Host macOS actual SDK only; no ARM/device/timing/perceptual/quality claim.','Counts Path base frames, not FLOPs;1x core and setup excluded. Replay/fade counts overlap render total.','Synthetic narrow cohort is not universal proof or click qualification.','Depends on050 staged source; production unchanged.'])
(A/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(runs))
assert runs['candidate']['above_ceiling_render_calls']==0 and runs['guard_disabled']['above_ceiling_render_calls']>0
