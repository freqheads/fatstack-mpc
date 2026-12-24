from pathlib import Path
import shutil, subprocess, json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-085');p.mkdir(exist_ok=True)
src=Path('/private/tmp/fatstack-swarm-050/src');shutil.copytree(src,p/'src',dirs_exist_ok=True)
f=p/'src/Fatstack.cpp';s=f.read_text().replace('class FatstackSkin final : public mpc::Plugin {','class FatstackSkin final : public mpc::Plugin {\npublic:').replace('private:','public:');f.write_text(s)
h=p/'src/LimiterIsland.h';h.write_text(h.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:'))
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
b=subprocess.run(cmd,capture_output=True,text=True);(p/'build.log').write_text(b.stdout+b.stderr)
if b.returncode:raise RuntimeError(b.stderr)
t=subprocess.run([str(p/'test')],capture_output=True,text=True);print(t.stdout,t.stderr);assert t.returncode==0
rows=json.loads(t.stdout)
r={'worker_id':'085','question':'Actual SDK050 dual-graph per-instance allocation, scratch capacity and bounded history','kind':'experiment','status':'implemented_and_tested','method':'Global C++ new/delete requested-byte tracker, constructor through prepare; actual SDK headers and050 dual-graph source; staged public access for capacities only.12 configurations; no processing or CPU timings.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(a/'run.py'),cmd],'hashes':{str(x):sha256(x) for x in [a/'test.cpp',a/'run.py',src/'Fatstack.cpp',src/'LimiterIsland.h',f,h,p/'test']},'scalar_results':rows,'conclusions':['Prepared memory includes all four legacy full-core engines plus common core and adaptive island; island.storageBytes alone is not total allocation.','Repeated same-rate/same-capacity prepare and smaller reserve allocate zero; growth is retained through smaller reserve; destruction returns tracked allocations to baseline.'],'limits':['Native macOS scalar FIR backend; not MPC execution or CMSIS backend memory qualification.','Requested C++ heap bytes exclude allocator metadata/rounding, stack, library globals and any direct C malloc or host-owned allocations.','Operator new tracking is diagnostic instrumentation, not production allocator or CPU evidence.','No signal quality, callback allocation, hardware, listening or performance claims.']}
(a/'result.json').write_text(json.dumps(r,indent=2))
