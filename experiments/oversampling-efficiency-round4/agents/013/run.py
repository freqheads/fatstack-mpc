"""Study013 adapter to maintained DSP Lab compile/workspace comparison API."""
from pathlib import Path
import json,datetime,sys
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-013')
inc=stage/'dsp-lab/src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'probe.cpp',out/'PLAN.json',out/'run.py',inc/'dsp_lab/runtime_valid_prefix_output.hpp',stage/'dsp-lab/docs/proposals/valid-prefix-output.md']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},policies={'reference':flags+['-ffp-contract=off','-fno-fast-math'],'candidate':flags},input='Deterministic literal bit patterns, integer block schedule, no RNG/audio corpus',criteria='zero probe assertions; exactstdout across policy builds',scope='No CPU plans in source lock'),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
