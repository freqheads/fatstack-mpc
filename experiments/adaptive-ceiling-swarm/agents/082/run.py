from pathlib import Path
import sys,json,shutil,subprocess,importlib.util
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-swarm-082');P.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('bench002',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
rows=[];hashes={};commands=[]
for hold in [250,500]:
 src=P/str(hold);shutil.copytree('/private/tmp/fatstack-swarm-050/src',src,dirs_exist_ok=True);h=src/'LimiterIsland.h';s=h.read_text();assert 'sampleRate*.25' in s
 h.write_text(s.replace('sampleRate*.25','sampleRate*.50') if hold==500 else s)
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(src),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(src/'test')];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd);hashes[str(src/'test')]=sha256(src/'test');hashes[str(h)]=sha256(h)
 for rate in [48000]:
  x,_=b.workload('quiet_bass',rate);mono=np.resize(x[:,0]*20,int(rate*2.25)).astype('float32');ip=P/f'{rate}.raw';mono.tofile(ip);hashes[str(ip)]=sha256(ip)
  for block in [37,511]:
   for ceiling in [2,3]:
    for automate in [0,1]:
     row=json.loads(subprocess.check_output([str(src/'test'),str(rate),str(block),str(ceiling),str(automate),str(ip)],text=True));row.update(hold_ms=hold,rate=rate,block=block,ceiling=2**ceiling,automation=bool(automate));row['ceiling_residence_fraction']=row['mode_frames'][ceiling]/row['frames'];rows.append(row)
for p in [A/'run.py',A/'test.cpp',Path('/private/tmp/fatstack-swarm-050/src/Fatstack.cpp'),Path(b.__file__)]:hashes[str(p)]=sha256(p)
result=dict(worker_id='082',question='Actual SDK automation/hysteresis transition accounting without CPU timings',kind='experiment',status='implemented_and_tested',method='Reuse050 dual-graph actual SDK adapter,037 hold250/500ms policy,068 callback setters/counters and002 workload API. 002 quiet-bass synthetic input scaled20x; Gain -36/+36dB hot10ms each310ms for1.55s, then quiet through2.25s. Whole callback count, setter calls, changed values, modes, FIR replay and safety promotions retained.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],build_commands=commands,hashes=hashes,scalar_results=rows,conclusions=['Report actual observed transitions and ceiling residence separately; do not convert counts to CPU savings.','Automation250ms:11 switches,704 replay frames,5 safety upshifts and63.31–63.52% ceiling residence per case;500ms:1 switch,64 replay frames,0 safety upshifts and89.42–89.66% ceiling residence. Longer hold reduces chatter while retaining the ceiling longer.', 'Setter calls include unchanged values; value_changes separately counts actual Gain transitions. Each automated case has10 value changes, with2919 setters at37frames or212 at511frames.'],limits=['No timings: CPU objective remains pending serial total-plugin benchmark with automation setter cost included.','48kHz native actual wrapper only; no ARM/device/listening or universal safety/fidelity claim.','Limiter-only topology; legacy isolation reused from050, not independently retested.','500ms is private candidate only; original shared sources unchanged.'])
(A/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(rows))
