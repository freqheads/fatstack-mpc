from pathlib import Path
import json,subprocess
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-072')
parent=json.loads((H.parent/'059/result.json').read_text())
cmd=parent['commands'][0]; src=cmd.index('/private/tmp/fatstack-r2-059/src/Fatstack.cpp')
cmd=cmd[:src]+[str(H/'stress.cpp')]+[s for s in cmd if s.endswith('.o')]+['-o',str(O/'stress')]
build=subprocess.run(cmd,capture_output=True,text=True)
run=subprocess.run([str(O/'stress')],capture_output=True,text=True) if build.returncode==0 else None
r=dict(worker_id='072',question='New backend1x/2x/4x/8x automation and capacity/rate changes with exact legacy graph dispatch',kind='experiment',status='passed' if run and run.returncode==0 else 'failed',method='Actual integrated059 full SDK wrapper compared at identical callback/event schedules against041 adaptive wrapper and released legacy wrapper loaded with released chunks. Six sequential rates, four capacities and 20 control events each, ceiling automation and mono/antiphase/decorrelation, startup/silence/tails; complete outputs word compared. No cross-block invariance assumption.',commands=[cmd,[str(O/'stress')]],build=dict(returncode=build.returncode,stderr=build.stderr),execution=dict(returncode=run.returncode,stdout=run.stdout,stderr=run.stderr) if run else None,scalar_results=json.loads(run.stdout) if run and run.stdout.startswith('{') else {},hashes={'source':sha256(H/'stress.cpp'),'recipe':sha256(H/'run.py'),'candidate_source':sha256(Path('/private/tmp/fatstack-r2-059/src/Fatstack.cpp'))},conclusion='See exact full-record word counts; finite lifecycle cohort does not prove universal equality.',limits=['Native Apple ARM64 only; no MPC hardware, CPU timing or listening.','SDK headers/libraries reused unchanged; not ASan/UBSan.','Automation is callback boundary, matching current API; no claim of arbitrary sample-accurate controls.','No quality improvement or fixed-ceiling equivalence claim; adaptive comparison isolates059 against041.'],candidate_path='/private/tmp/fatstack-r2-059/auto.dylib')
r['candidate_source_hashes']={str(p.relative_to('/private/tmp/fatstack-r2-059/src')):sha256(p) for p in sorted(Path('/private/tmp/fatstack-r2-059/src').rglob('*')) if p.is_file()}
for name,path in [('binary',O/'stress'),('input',O/'input.bin'),('reference041',Path('/private/tmp/fatstack-r2-041/auto.dylib')),('released',Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'))]:
 if path.exists():r['hashes'][name]=sha256(path)
write_json(H/'result.json',r);print(r['status'],r['scalar_results']);print(build.stderr[-1000:])
