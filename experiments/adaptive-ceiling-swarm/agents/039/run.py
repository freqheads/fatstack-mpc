"""Bounded plugin-specific boundary witness; no timing or audio artifacts."""
import json, subprocess
from pathlib import Path
from dsp_lab.provenance import sha256

here=Path(__file__).resolve().parent
root=here.parents[3]
scratch=Path('/private/tmp/fatstack-swarm-039');scratch.mkdir(exist_ok=True)
original=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h')
staged=scratch/'LimiterIsland.h'
staged.write_text(original.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic: // test-only access; arithmetic unchanged',1))
shared=root.parent/'dsp-lab/src/dsp_lab/include'
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(scratch),'-I'+str(root/'plugins/Fatstack/src'),'-I'+str(shared),str(here/'test.cpp'),'-o',str(scratch/'test')]
subprocess.run(cmd,check=True)
raw=subprocess.check_output([str(scratch/'test')],text=True)
(scratch/'raw.json').write_text(raw)
cases=json.loads(raw)
report=dict(worker_id='039',question='Minimal replay support: actual63 versus64 boundary',kind='experiment',status='measured',method='Reuse003 Path unchanged except public test access, current shared scalar PolyphaseFirF64/FirF64; continuous128-frame history versus reset+63/64 replay, then all128 subsequent outputs. Factors2/4/8; isolated0.1 and10 impulses64 frames before switch plus nonlinear deterministic diagnostic. No fitting/exclusions.',commands=[cmd,[str(scratch/'test')]],hashes={str(p):sha256(p) for p in [here/'test.cpp',here/'run.py',original,staged,shared/'dsp_lab/runtime_fir.hpp',root/'plugins/Fatstack/src/DynamicsMath.h',root/'plugins/Fatstack/src/FastApproxMath.h',scratch/'test']},results=cases,summary=dict(cases=len(cases),failed63=sum(c['double_unequal63']>0 for c in cases),failed64=sum(c['double_unequal64']>0 for c in cases),compared_stereo_words_per_replay=9*128*2),analytic=dict(fir_taps='32F+1 each',combined_support='Interpolation depends on32 previous base frames; decimator adds32 base frames. Phase0 output at t can depend on x[t-64]. Memoryless clip adds no signal state. Replay64 reconstructs next output;63 can omit x[t-64].',coefficient_endpoint='Current floating Blackman endpoints are tiny nonzero, not exact zeros; witness survives final float cast on this host.',metadata='Knee interpolation uses t-16/t-15 during replay:64 replay requires80 historical metadata frames;128-frame ring suffices before current writes.'),conclusions=['64 sufficient in all9 cases;63 fails6 impulse witnesses, including finalFloat output.','Retain64 for bit exact semantics;63 error is extremely small, and nonlinear dense fixture rounds it away.','Consistent with038 randomized64 replay replication; this boundary witness supplements it.'],limits=['Native scalar only; no CMSIS/ARM/device or full wrapper execution in this test.','Strict contraction disabled; production contraction and denormal/FTZ settings may change tiny boundary visibility.','Bound concerns signal replay, not detector80-frame history or crossfade/callback scheduling.','No CPU timings, fidelity/listening claims, or promotion.','Three fixtures across three factors are not universal numerical proof; mathematical support upper bound assumes current stateless clip/FIR topology.'])
(here/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['summary']))
