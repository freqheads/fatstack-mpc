from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent; tree=Path('/private/tmp/fatstack-r4-050/dsp-lab');inc=tree/'src/dsp_lab/include'
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
files=[out/'PLAN.json',out/'run.py',tree/'examples/route_ledger.cpp',inc/'dsp_lab/runtime_route_ledger.hpp',tree/'docs/proposals/route-ledger.md']
(out/'LOCK.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sources':{str(p):sha256(p) for p in files},'reference_flags':flags+['-ffp-contract=off','-fno-fast-math'],'candidate_flags':flags},indent=2)+'\n')
r=compare_programs(tree/'examples/route_ledger.cpp',[inc],[inc],compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n'); print(json.dumps(r,indent=2))
