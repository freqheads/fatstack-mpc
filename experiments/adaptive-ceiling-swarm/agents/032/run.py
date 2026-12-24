from pathlib import Path
import subprocess,json,hashlib,shutil
here=Path(__file__).resolve().parent
tmp=Path('/private/tmp/fatstack-swarm-032');tmp.mkdir(exist_ok=True)
source=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h')
(tmp/'Public.h').write_text(source.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:'))
for name in ('DynamicsMath.h','FastApproxMath.h'):shutil.copy(source.parent/name,tmp/name)
inc=subprocess.check_output(['/private/tmp/fatstack-1.3-release-venv/bin/python','-c','from dsp_lab.cpp import get_include;print(get_include())'],text=True).strip()
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+inc,'-I'+str(tmp),str(here/'test.cpp'),'-o',str(tmp/'test')]
subprocess.run(cmd,check=True)
evidence=json.loads(subprocess.check_output([str(tmp/'test')],text=True))
shutil.copy(tmp/'cases.jsonl',here/'cases.jsonl')
controls={}
for worker in ['022','023']:
 p=Path('/private/tmp/fatstack-swarm-'+worker+'/test')
 controls[worker]=json.loads(subprocess.check_output([str(p)],text=True))
paths=[source,here/'cases.jsonl',here/'test.cpp',here/'run.py',tmp/'test',Path('/private/tmp/fatstack-swarm-022/test'),Path('/private/tmp/fatstack-swarm-023/test')]
r=dict(worker_id='032',question='Peak-envelope bound versus exact phase-L1 certificate with adversarial impulses',kind='experiment',status='implemented_and_tested',method='Run actual003 Path polyphase FIR with its actual coefficients; sign-align finite impulse trains to each phase, plus single and adjacent double impulses. Compare peak-only and maximum phase-L1 sufficient bounds to actual preclip interpolation. Rerun actual022 cached extrema and023 monotonic history mechanism control executables.',commands=['python3 experiments/adaptive-ceiling-swarm/agents/032/run.py'],hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},scalar_results=evidence,control_results=controls,conclusions=['Peak-only envelope cannot replace phase-L1 scaling: preserved adversarial finite impulse trains produce false-safe decisions.','Phase-L1 uses exact phase absolute coefficient sums, but remains a conservative sufficient bound, not an exact per-signal clipping decision.','022 cache and023 exact expiry controls pass on rerun; these optimize extrema maintenance and do not remove interpolation gain.'],limits=['Finite synthetic standalone FIR cohort, constant knee0.9, zero reset and64-frame inputs; Float cast/clip, knee interpolation, wrapper/state transitions and output fidelity not tested.','Single/adjacent impulse failures reported separately from signed impulse trains; no false-safe cases discarded.','No CPU timing, hardware or listening claim; no reusable runtime change or production source edits.','References staged003/022/023 resources; runnable script requires those resources.'])
(here/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(evidence))
