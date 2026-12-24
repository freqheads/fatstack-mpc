from pathlib import Path
import json
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import sha256
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-089/dsp-lab');inc=stage/'src/dsp_lab/include'
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
objs=[Path('/private/tmp/fatstack-r2-023/objects')/n for n in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
flags=['-std=c++17','-O1','-g','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16','-fsanitize=address,undefined','-fno-omit-frame-pointer']+[str(p) for p in objs]
includes=[inc,cmsis/'Include',cmsis/'PrivateInclude',cmsis/'ComputeLibrary/Include']
files=[out/'probe.cpp',out/'run.py',inc/'dsp_lab/runtime_cmsis_fir_f32.hpp',inc/'dsp_lab/runtime_fir_f32.hpp',inc/'dsp_lab/runtime_prepared_ceiling_bank.hpp']+objs
(out/'LOCK.json').write_text(json.dumps({'sources':{str(p):sha256(p) for p in files},'flags':flags,'policies':['contraction-off/no-fast-math','compiler-default contraction']},indent=2)+'\n')
try:
 r=compare_programs(out/'probe.cpp',includes,includes,compiler='clang++',flags=flags+['-ffp-contract=off','-fno-fast-math'],candidate_flags=flags)
 (out/'runs.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
except Exception as e:
 (out/'build-failure.json').write_text(json.dumps({'exception':repr(e),'stdout':str(getattr(e,'stdout',None)),'stderr':str(getattr(e,'stderr',None))},indent=2)+'\n');raise
