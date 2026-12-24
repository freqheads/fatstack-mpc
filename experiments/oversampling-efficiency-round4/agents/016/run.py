"""Study016 composition of DSP Lab native comparison/provenance APIs."""
from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-016/dsp-lab')
inc=stage/'src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'probe.cpp',out/'PLAN.json',out/'run.py',inc/'dsp_lab/runtime_epoch_history.hpp',stage/'docs/proposals/epoch-history.md']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},policies=dict(reference=flags+['-ffp-contract=off','-fno-fast-math'],candidate=flags),scope='No CPU plans or candidate outputs in source lock'),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
