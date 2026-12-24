"""031 exact model probe, maintained DSP Lab compile/workspace/provenance APIs."""
from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent;tree=Path('/private/tmp/fatstack-r4-031/dsp-lab');inc=tree/'src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'probe.cpp',out/'run.py',out/'PLAN.json',inc/'dsp_lab/runtime_automated_knee_budget.hpp',tree/'docs/proposals/automated-knee-budget.md']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},reference_flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags,scope='Source/protocol frozen before outputs; no CPU protocol'),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
