from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent;stage=Path('/private/tmp/fatstack-r4-026');inc=stage/'dsp-lab/src/dsp_lab/include';src=stage/'src'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'PLAN.json',out/'probe.cpp',out/'run.py',inc/'dsp_lab/runtime_revision_value_cache.hpp',stage/'dsp-lab/docs/proposals/revision-value-cache.md',src/'DynamicsMath.h',src/'FastApproxMath.h']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},reference_flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags,criterion='exact_words and revision checks failures0; all three negative controls nonzero',source_lock_excludes_cpu_plans=True),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc,src],[inc,src],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
