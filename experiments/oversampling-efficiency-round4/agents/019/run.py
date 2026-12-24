"""Fatstack019 concrete adapter to DSP Lab's C++ disposable comparison API."""
from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
p=Path(__file__).resolve().parent;t=Path('/private/tmp/fatstack-r4-019');inc=t/'dsp-lab/src/dsp_lab/include'
c=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
objects=[Path('/private/tmp/fatstack-r2-023/objects')/(n+'.o') for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-DARM_MATH_NEON','-DDISABLEFLOAT16',*map(str,objects)]
files=[p/'probe.cpp',p/'PLAN.json',p/'run.py',inc/'dsp_lab/runtime_cmsis_fir_f32.hpp',t/'control.hpp',t/'negative.hpp',t/'dsp-lab/docs/proposals/dirty-live-history.md',*objects]
(p/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(f):sha256(f) for f in files},note='Source/input/protocol lock excludes mutable CPU plans. Existing vendorobjects unchanged in bothpolicies.'),indent=2)+'\n')
includes=[inc,inc/'dsp_lab',c/'Include',c/'PrivateInclude',c/'ComputeLibrary/Include']
r=compare_programs(p/'probe.cpp',includes,includes,compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(p/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
