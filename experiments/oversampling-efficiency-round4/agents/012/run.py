"""Bounded Fatstack Frame-layout probe; no clocks or reusable orchestration layer."""
from pathlib import Path
import json,hashlib,datetime,subprocess,difflib,shutil
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-012')
header=stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_split_history.hpp'
contract=stage/'dsp-lab/docs/proposals/split-history.md'
base=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),'-I'+str(stage/'src'),str(out/'probe.cpp')]
cmds={p:base+flags+['-o',str(stage/p)] for p,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('default',[])]}
files=[header,contract,out/'probe.cpp',out/'run.py']+list((stage/'src').glob('*.h'))
(out/'LOCK.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan='65549 frames; full current/16/32/80 lookbacks plus all128 slots every37;5resets; signedzero subnormal infinity NaN; no fitting or clocks; private transport only, not full-consumer',commands=cmds,sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}),indent=2)+'\n')
results={}
for name,cmd in cmds.items():
 c=subprocess.run(cmd,capture_output=True,text=True);r=dict(command=cmd,compile_status=c.returncode,compile_stderr=c.stderr)
 if c.returncode==0:
  q=subprocess.run([str(stage/name)],capture_output=True,text=True);r.update(status=q.returncode,stdout=q.stdout,stderr=q.stderr,binary_sha256=hashlib.sha256((stage/name).read_bytes()).hexdigest())
  try:r['scalars']=json.loads(q.stdout)
  except ValueError:pass
 results[name]=r
(out/'runs.json').write_text(json.dumps(results,indent=2)+'\n')
for src in [header,contract]:shutil.copy2(src,out/src.name)
patch=''
for src,rel in [(header,'src/dsp_lab/include/dsp_lab/runtime_split_history.hpp'),(contract,'docs/proposals/split-history.md')]:patch+=''.join(difflib.unified_diff([],src.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+rel))
(out/'dsp-lab.patch').write_text(patch)
print(json.dumps(results,indent=2))
