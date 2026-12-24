from pathlib import Path
import sys,json,shutil,subprocess,importlib.util
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-swarm-087');S=P/'src'
shutil.copytree('/private/tmp/fatstack-swarm-050/src',S,dirs_exist_ok=True)
h=S/'LimiterIsland.h';s=h.read_text();s=s.replace('class FatstackLimiterIsland {','inline std::array<std::uint64_t,8> cost087{};\nclass FatstackLimiterIsland {')
s=s.replace('for(int c=0;c<2;++c){\n                std::array<double,64>', 'cost087[6]+=count;cost087[7]+=2*count*factor;\n            for(int c=0;c<2;++c){\n                std::array<double,64>')
s=s.replace('double peak=0;float knee=1;', '++cost087[0];cost087[1]+=std::min<std::uint64_t>(80,cursor);cost087[2]+=count;double peak=0;float knee=1;')
s=s.replace('change();\n        selectedFrames', 'change();cost087[3]+=count;if(remaining&&previous&&previous!=mode)cost087[4]+=count;cost087[5]+=std::min(remaining,count);\n        selectedFrames')
h.write_text(s)
spec=importlib.util.spec_from_file_location('b',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(S),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
subprocess.run(cmd,check=True,capture_output=True)
x,_=b.workload('quiet_bass',48000);ip=P/'input.raw';np.resize(x[:,0]*20,48000*3).astype('float32').tofile(ip)
rows=[]
for block in [37,128,511]:
 for ceiling in [1,2,3]:
  for duty in [0,1,10,50,100]:
   row=json.loads(subprocess.check_output([str(P/'test'),str(block),str(ceiling),str(duty),str(ip)],text=True));row.update(block=block,ceiling=2**ceiling,hot_duty_percent=duty);rows.append(row)
paths=[A/'run.py',A/'test.cpp',h,S/'Fatstack.cpp',P/'test',ip,Path(b.__file__),R/'experiments/adaptive-ceiling-swarm/agents/081/test.cpp',R/'experiments/adaptive-ceiling-swarm/agents/082/test.cpp']
res=dict(worker_id='087',question='Actual amortized detector and handover accounting across quiet/hot duty cycles',kind='experiment',status='implemented_and_tested',method='Actual050 SDK dual graph/current250ms controller;002 quiet_bass scaled20, three seconds; callback Gain -36/+36dB under 1s periods. Counter instrumentation includes detector scans/current frames, history writes, extra crossfade-path render frames, actual fade frames, all FIR path base frames and stereo clip evaluations including replay. Cold startup retained; no timings or subtraction.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],build_command=cmd,hashes={str(p):sha256(p) for p in paths},scalar_results=rows,conclusions=['All observed work stays in total-plugin path; no occupancy-to-CPU conversion.','Detector history/current scans remain active for all oversampled ceilings and workloads. Crossfade work and FIR replay are additional work, not removed from totals.'],limits=['No CPU timings or CPU-saving result; counters themselves add overhead.','48kHz synthetic native limiter-only topology; no hardware/listening/fidelity acceptance.','Duty changes quantized to callback starts; actual hot frames reported separately.','Base-frame render and clip-evaluation counts are operation proxies; do not equal FIR MACs, CPU cycles or total plugin instructions. Legacy core/wrapper/setter/copy work executes but is not reduced to counts.'])
(A/'result.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps({'cases':len(rows),'all_finite':all(r['finite'] for r in rows),'example':rows[1]}))
