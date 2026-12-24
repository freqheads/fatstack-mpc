from pathlib import Path
import json,datetime
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent;stage=Path('/private/tmp/fatstack-r4-022/dsp-lab');inc=stage/'src/dsp_lab/include'
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP');objs=[Path('/private/tmp/fatstack-r2-023/objects')/n for n in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
flags=['-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16']+[str(p) for p in objs]
includes=[inc,Path('/private/tmp/fatstack-r3-post-balanced/src'),cmsis/'Include',cmsis/'PrivateInclude',cmsis/'ComputeLibrary/Include']
files=[out/'probe.cpp',out/'PLAN.json',out/'run.py',inc/'dsp_lab/runtime_prepared_ceiling_bank.hpp',inc/'dsp_lab/runtime_cmsis_fir_f32.hpp',stage/'docs/proposals/prepared-ceiling-bank.md',Path('/private/tmp/fatstack-r3-post-balanced/src/GuardbandCoefficients.h')]+objs
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources={str(p):sha256(p) for p in files},reference_flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags),indent=2)+'\n')
r=compare_programs(out/'probe.cpp',includes,includes,compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
(out/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
