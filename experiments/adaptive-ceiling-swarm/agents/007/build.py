import json,shutil,subprocess
from pathlib import Path
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc')
a=r/'experiments/adaptive-ceiling-swarm/agents/007'
record=json.loads((r/'experiments/adaptive-ceiling-swarm/agents/001/result.json').read_text())
for f in ('32','64'):
 d=Path('/private/tmp/fatstack-swarm-007')/f;shutil.copytree(Path('/private/tmp/fatstack-swarm-001')/f,d,dirs_exist_ok=True)
 p=d/'FatstackCore.h';s=p.read_text();s=s.replace('fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee)','static_cast<float>(a[ch][n])');p.write_text(s)
 p=d/'LimiterIsland.h';s=p.read_text().replace('fatstackDynamics::softClip(x,knee)','x');p.write_text(s)
 cmd=[v.replace('/private/tmp/fatstack-swarm-001/','/private/tmp/fatstack-swarm-007/') for v in record['builds'][f]['command']]
 subprocess.run(cmd,check=True,capture_output=True)
(a/'build-commands.json').write_text(json.dumps({f:record['builds'][f]['command'] for f in ('32','64')},indent=2))
