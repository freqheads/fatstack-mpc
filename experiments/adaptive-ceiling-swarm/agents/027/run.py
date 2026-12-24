from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-027');p.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
h=p/'src/LimiterIsland.h';src=h.read_text();needle='void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {'
assert src.count(needle)==1
src=src.replace('const bool linear=peak*interpolationBound<double(knee)*.98;', 'const bool linear=peak*interpolationBound<double(knee)*.98; auditUnsafe=!linear; if(audit && !linear)++unsafeChunks;')
h.write_text(src.replace(needle,needle+'\n            if(audit){work[factor==2?1:factor==4?2:3]+=count;if(factor>4)++violations;if(auditUnsafe && factor!=4)++unsafeLowCalls;}'))
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
if b.returncode:raise RuntimeError(b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True);print(t.stdout,t.stderr)
result={'worker_id':'027','question':'Actual A4 ceiling promotes2x to4x before unsafe chunk including active downward fade','kind':'experiment','status':'implemented_and_tested' if t.returncode==0 else 'measured','method':'Worker050 actual SDK staged source; instrument every Path::render including replay/fade and detector unsafe decisions. Silence settles/downshifts then abrupt +/-16 nonmusical input at varied host sample offsets. No timing.', 'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/027/run.py',cmd], 'hashes':{'source_LimiterIsland.h':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'instrumented_LimiterIsland.h':sha256(h),'Fatstack.cpp':sha256(p/'src/Fatstack.cpp'),'test.cpp':sha256(a/'test.cpp'),'binary':sha256(p/'test')},'scalar_results':json.loads(t.stdout),'conclusions':['See measured unsafe render violations and pre-onset low-mode coverage; no sample fidelity gate measured.'],'limits':['Private experimental SDK source, not production.','Unsafe means existing interpolation peak bound fails; not a new alias audibility certificate.','No8x render work permitted; setup coefficient generation not counted.','No hardware, CPU or listening claim.','Requires worker050 staged sources.']}
(a/'result.json').write_text(json.dumps(result,indent=2));raise SystemExit(t.returncode)
