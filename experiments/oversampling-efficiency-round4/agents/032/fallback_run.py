from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent;inc=Path('/private/tmp/fatstack-r4-032/dsp-lab/src/dsp_lab/include')
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
(out/'FALLBACK-LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),reason='Prospective supplemental exact-boundary test because main inputs produced zero undecided cases; original source/LOCK/runs unchanged',sources={str(p):sha256(p) for p in [out/'fallback.cpp',out/'fallback_run.py',inc/'dsp_lab/runtime_causal_crest_witness.hpp']},criteria='Four targeted unknown/invalid/signedzero/subnormal classifications; unknown and invalid must conservatively use high route.'),indent=2)+'\n')
r=compare_programs(out/'fallback.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'fallback-runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
