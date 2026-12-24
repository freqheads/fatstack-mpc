from pathlib import Path
import subprocess,json,shutil
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-045');p.mkdir(exist_ok=True)
src=Path('/private/tmp/fatstack-swarm-050/src')
for n in ['LimiterIsland.h','DynamicsMath.h','FastApproxMath.h']:shutil.copy(src/n,p/n)
commands=[];records={}
for name,extra in [('replay',[]),('shadow',['-DFATSTACK_ISLAND_SHADOW=1'])]:
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(p),*extra,str(a/'test.cpp'),'-o',str(p/name)]
 commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 with (p/(name+'.raw')).open('wb') as f:
  t=subprocess.run([str(p/name)],stdout=f,stderr=subprocess.PIPE,check=True)
 records[name]=json.loads(t.stderr)
x=np.fromfile(p/'replay.raw',dtype=np.float32);y=np.fromfile(p/'shadow.raw',dtype=np.float32)
metrics={'float_words':int(x.size),'unequal_words':int(np.count_nonzero(x.view('u4')!=y.view('u4'))),'max_abs_residual':float(np.max(np.abs(x.astype(float)-y))),'nonfinite_words':int(np.count_nonzero(~np.isfinite(x)))}
result={'worker_id':'045','question':'Does a long silent certificate or interrupted processing allow unsafe wake at a lower factor?','kind':'experiment','status':'measured','method':'Actual worker050 limiter-island class with 2-second processed silence; ceilings4/8; callbacks1/37/64; wake at +/-8 limiter amplitude, optional knee drop .9 to .025 during no-call suspension. Compare finite-history replay against continuously processed 2/4/8 shadows byte-for-byte over complete records, with no fitting. No-call suspension is modeled without wall sleep because source reads no wall clock.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/045/run.py',*commands],'hashes':{n:sha256(p/n) for n in ['LimiterIsland.h','DynamicsMath.h','FastApproxMath.h','replay','shadow','replay.raw','shadow.raw']},'test_sha256':sha256(a/'test.cpp'),'scalar_results':{'runs':records,'comparison':metrics},'conclusions':['All12 wakes promoted to chosen ceiling before rendering hot chunk; finite-history replay matched continuous shadows exactly.' if not metrics['unequal_words'] else 'Replay differs from continuous shadows; retained failure.'],'limits':['Limiter class cohort, not full wrapper or core; synthetic limiter-input diagnostics only.','2 seconds processed silence plus modeled no-call suspension; not a literal multiminute host pause.','Only48kHz, scalar FIR backend and4/8 ceilings; no reset/state migration claim.','No CPU timing, MPC execution, listening or general fidelity certificate.']}
(a/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['scalar_results'],indent=2))
