from pathlib import Path
import subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
here=Path(__file__).resolve().parent
tmp=Path('/private/tmp/fatstack-swarm-097');tmp.mkdir(exist_ok=True)
src=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h')
s=src.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
s=s.replace('const bool linear=peak*interpolationBound<double(knee)*.98;','const bool linear=peak*interpolationBound<double(knee)*.98;certificate=linear;if(linear)++safeChunks;else ++unsafeChunks;')
s=s.replace('const float x=float(hi[n*factor+phase]);','const float x=float(hi[n*factor+phase]);observePhase(x,knee);')
(tmp/'Instrumented.h').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(tmp),'-I'+str(src.parent),str(here/'test.cpp'),'-o',str(tmp/'test')]
subprocess.run(cmd,check=True,capture_output=True)
p=subprocess.run([str(tmp/'test')],capture_output=True,text=True)
r=json.loads(p.stdout)
write_json(here/'result.json',dict(worker_id='097',question='Try adversarial sequence designed to falsify linear certificate under current-phase interpolation',kind='experiment',status='implemented_and_tested',method='Instrument actual003 automatic certificate and actual Path::render preclip Float input/current fractional-phase knee; continuous shadow renders2/4/8x. Nine22000-frame stereo cases: callbacks1/37/64 and phase-sign/alternating/sparse-hot patterns; near-margin inputs, hot excursion, rapid knee steps/ramps. No fitted values or omitted startup.',commands=[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(here/'run.py')],cmd,[str(tmp/'test')]],hashes={str(f):sha256(f) for f in [src,src.parent/'DynamicsMath.h',src.parent/'FastApproxMath.h',tmp/'Instrumented.h',tmp/'test',here/'test.cpp',here/'run.py']},scalar_results=r,conclusions=['No false-safe certificate observed in this finite adversarial current-phase cohort.' if not r['certificate_false_safe'] else 'Certificate falsified; retain failures.','Rejected phases include actual clipping, establishing a nontrivial negative control.'],limits=['Finite test pass is not proof of certificate soundness or universal fidelity.','Actual003 scalar FIR/capture paths, not full050 SDK wrapper/state or production integration.','Inputs and knees supplied directly at limiter boundary; no compressor/control smoothing coverage.','No CPU timings, ARM/device execution, perceptual acceptance, total-plugin quality/CPU claim, nonfinite control coverage.']))
print(json.dumps(r));raise SystemExit(p.returncode)
