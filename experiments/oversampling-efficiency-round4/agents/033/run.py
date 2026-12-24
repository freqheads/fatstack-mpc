from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent;stage=Path('/private/tmp/fatstack-r4-033');inc=stage/'dsp-lab/src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage)]
files=[out/'PLAN.json',out/'probe.cpp',out/'run.py',stage/'GuardbandCoefficients.h',inc/'dsp_lab/runtime_derivative_tail.hpp',stage/'dsp-lab/docs/derivative-tail-envelope.md']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},reference_flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags,criteria='Declared diagnostic bound, no actual Float outward-rounding permit; all negative failures retained'),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
