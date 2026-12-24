from pathlib import Path
import json,shutil,subprocess
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-swarm-064');P.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-swarm-050/src',P/'src',dirs_exist_ok=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
subprocess.run(cmd,check=True,capture_output=True)
rows=[]
for c,name in enumerate(['alternating_signed_zero','smallest_subnormal','largest_subnormal','smallest_normal','bipolar_impulse_tail']):
 for factor in [0,3]:
  base=None
  for mode in range(8):
   out=P/f'{c}-{factor}-{mode}.raw';r=json.loads(subprocess.check_output([str(P/'test'),str(c),str(mode),str(factor),str(out)],text=True));x=np.fromfile(out,dtype=np.float32)
   if mode==0:base=x.copy()
   r.update(case=name,factor_parameter=factor,rounding=['nearest','down','up','towardzero'][mode//2],flush_to_zero=bool(mode%2),finite=bool(np.isfinite(x).all()),negative_zero_words=int(np.count_nonzero(x.view('uint32')==0x80000000)),subnormal_words=int(np.count_nonzero((np.abs(x)>0)&(np.abs(x)<np.finfo('float32').tiny))),unequal_vs_nearest_gradual=int(np.count_nonzero(x.view('uint32')!=base.view('uint32'))),output_sha256=sha256(out),fpcr_preserved=r['fpcr_before']==r['fpcr_after']);rows.append(r)
result=dict(worker_id='064',question='Denormals, signed zero and floating-point environment effects',kind='experiment',status='implemented_and_tested',method='Worker050 actual SDK staged candidate, untouched private copy. 48kHz stereo block37,16384 frames,100 Fatness/Color,+36dB Gain; 1x and adaptive8x ceiling; five bit-defined diagnostic inputs across four rounding modes and ARM64 FPCR flush-to-zero on/off. Rounding/flush changes are test-only, restored on exit. Entire output retained privately; no timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={'test.cpp':sha256(A/'test.cpp'),'binary':sha256(P/'test'),'Fatstack.cpp':sha256(P/'src/Fatstack.cpp'),'LimiterIsland.h':sha256(P/'src/LimiterIsland.h')},scalar_results=rows,conclusions=[],limits=['ARM64 macOS native only; no MPC execution, timing, listening or quality-over1x claims.','Only one sample rate/callback/control setting; narrow diagnostics do not establish general fenv invariance.','Production sources, contraction and denormal defaults unchanged; alternate FPCR environments are sensitivity diagnostics.','Candidate private worker050 source, not released consumer or independent high-quality reference.'])
result['conclusions']=[f"{len(rows)} actual cases; all finite={all(x['finite'] for x in rows)}; all FPCR control settings preserved={all(x['fpcr_preserved'] for x in rows)}.",f"{sum(x['unequal_vs_nearest_gradual']>0 for x in rows)} cases differ bitwise from nearest gradual-underflow reference; alternate floating-point environments are not behavior-preserving by assumption."]
(A/'result.json').write_text(json.dumps(result,indent=2));print(result['conclusions'])
