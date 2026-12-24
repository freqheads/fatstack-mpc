from pathlib import Path
import json
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent
inc=Path('/private/tmp/fatstack-r4-041/dsp-lab/src/dsp_lab/include')
root=out.parents[3]
files=[out/'probe.cpp',out/'run.py',out/'dsp-lab.patch',inc/'dsp_lab/runtime_reset_generation_value_cache.hpp',root/'experiments/oversampling-efficiency-round4/coordinator/native-cache.patch',root/'experiments/oversampling-efficiency-round4/agents/003/runtime_tagged_value_cache.hpp',root/'experiments/oversampling-efficiency-round4/agents/026/runtime_revision_value_cache.hpp']
lock={'worker':'041','objective':'reset-generation exhaustion and observed source epoch invalidation; no CPU timing','source_sha256':{str(p):sha256(p) for p in files},'policies':['contraction off/no fast math','compiler default'],'frozen_cases':['reset reuse','source epoch revisit','frame collision','uint64 boundary','uint8 full generation rollover','4096 reset reuse pairs','signed zero and qnan payload','broken rollover and omitted reset negative controls']}
(out/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n')
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
