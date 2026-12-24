"""Untimed adversarial reporting audit of the actual second-round coordinator."""
from pathlib import Path
import json, subprocess
from dsp_lab.provenance import sha256, write_json
ROOT=Path(__file__).resolve().parents[4]
BASE=ROOT/'experiments/oversampling-near1x-round2'
OUT=BASE/'agents/099'
TMP=Path('/private/tmp/fatstack-r2-099')
PY='/private/tmp/fatstack-1.3-release-venv/bin/python'
HARNESS=BASE/'coordinator/cpu.py'
invalid=TMP/'invalid.dylib'; invalid.write_text('deliberately invalid native plugin\n')
stale=TMP/'stale'; stale.mkdir(exist_ok=True)
sentinel=stale/'quality.json'; sentinel.write_text('{"status":"complete","sentinel":"must survive"}\n')
before=sha256(sentinel)
common=[PY,str(HARNESS),'--quality-only','--workloads','quiet_bass','--blocks','128','--ceilings','1x']
records=[]
for name,candidate,output in [('stale','bad='+str(invalid),stale),('missing','missing='+str(TMP/'missing.dylib'),TMP/'missing-output'),('invalid','bad='+str(invalid),TMP/'invalid-output')]:
 cmd=common+['--candidate',candidate,'--output',str(output)]
 p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=35)
 records.append({'test':name,'command':cmd,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'files':{f.name:{'sha256':sha256(f),'record':json.loads(f.read_text())} for f in output.glob('*.json')} if output.exists() else {}})
write_json(OUT/'negative-controls.json',{'timing_requested':False,'tests':records,'stale_sentinel_unchanged':sha256(sentinel)==before})
launch=json.loads((BASE/'agents/100/launches.json').read_text())
write_json(OUT/'launch-snapshot.json',launch)
print(json.dumps({'guards':[{ 'test':r['test'],'returncode':r['returncode'],'files':list(r['files'])} for r in records], 'stale_unchanged':sha256(sentinel)==before,'launch_keys':list(launch)},indent=2))
