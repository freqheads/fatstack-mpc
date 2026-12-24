"""Study017 adapter to maintained DSP Lab C++ differential workspace API."""
from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-017/dsp-lab')
inc=stage/'src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'PLAN.json',out/'probe.cpp',out/'run.py',inc/'dsp_lab/runtime_ring_spans.hpp',stage/'docs/proposals/ring-spans.md']
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},reference_flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags,criteria='zero failed exact assertions and exact policy stdout',source_lock_excludes_cpu_plans=True),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
