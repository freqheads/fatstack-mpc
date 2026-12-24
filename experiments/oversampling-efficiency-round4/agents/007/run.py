"""Specific worker007 build and exactness receipt; no timing."""
from pathlib import Path
import subprocess,datetime,json,shutil,difflib
from dsp_lab.provenance import sha256,write_json
p=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-007')
source=stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_constant_run_ring.hpp'
doc=stage/'dsp-lab/docs/proposals/constant-run-ring.md'
for a,b in [(source,p/source.name),(doc,p/'CONTRACT.md')]:shutil.copyfile(a,b)
patch=''
for file,relative in [(source,'src/dsp_lab/include/dsp_lab/'+source.name),(doc,'docs/proposals/constant-run-ring.md')]:
 patch+=''.join(difflib.unified_diff([],file.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+relative))
(p/'dsp-lab.patch').write_text(patch)
write_json(p/'LOCK.json',dict(frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(x):sha256(x) for x in [p/'PLAN.json',p/'probe.cpp',source,doc]},cpu_plan='none'))
rows=[]
for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
 binary=stage/('probe-'+policy)
 argv=['clang++','-std=c++17','-O2',*flags,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),str(p/'probe.cpp'),'-o',str(binary)]
 c=subprocess.run(argv,capture_output=True,text=True)
 row=dict(policy=policy,command=argv,compile_exit=c.returncode,compile_stderr=c.stderr)
 if c.returncode==0:
  r=subprocess.run([str(binary)],capture_output=True,text=True);row.update(run_exit=r.returncode,stderr=r.stderr,scalars=json.loads(r.stdout),binary_sha256=sha256(binary))
 rows.append(row)
write_json(p/'result.json',dict(status='complete',worker='007',kind='implementation',source_tree=str(stage/'dsp-lab'),objective='Replace repeated constant-knee scans with valid retained run metadata',rows=rows,whole_consumer_qualified=False,limits=['Standalone metadata and phase-expression probe only; no integrated wrapper or wheel qualification','Adapter must seed default prehistory and append committed knees exactly once before any queried warm/replay render','No CPU clocks or gain/latency/fidelity/listening/hardware claims','Knee reads reduced but metadata writes and state storage added; net cost unknown','uint64 index wrap requires reset; queries over capacity fail closed','Known8kColor44.1kstartup and physical passband failures remain unresolved'],hashes={str(x.name):sha256(x) for x in [p/'PLAN.json',p/'LOCK.json',p/'probe.cpp',p/'dsp-lab.patch',p/source.name,p/'CONTRACT.md']}))
