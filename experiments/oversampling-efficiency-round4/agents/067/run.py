from pathlib import Path
import json,shutil,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; R=A.parents[3]; O=Path('/private/tmp/fatstack-r4-067'); B=Path('/private/tmp/fatstack-r3-post-balanced')
if not (O/'src').exists():shutil.copytree(B/'src',O/'src')
cmd=json.loads((R/'experiments/oversampling-efficiency-round4/agents/065/result.json').read_text())['commands'][0]
cmd=[str(A/'host.cpp') if x.endswith('/065/host.cpp') else str(O/'host') if x=='/private/tmp/fatstack-r4-065/host' else x for x in cmd]
inputs=[A/'host.cpp',A/'run.py',*(O/'src').glob('*')]
write_json(A/'plan.json',{'question':'067 all factory preset Output trim lineage audit','controls':{'physical_db':[-24,-9.5,0,3.25,10,12],'normalization':'(dB+24)/36','lineages':['legacy MPCP v1 empty extras','modern MPCP v2 FSAC1 adaptive'],'reselection':2},'command':cmd,'no_audio':True,'hashes':{str(p):sha256(p) for p in inputs if p.is_file()}})
b=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(b.stdout+b.stderr)
r=subprocess.run([str(O/'host')],capture_output=True,text=True) if b.returncode==0 else b
(O/'run.log').write_text(r.stdout+r.stderr)
files=[*inputs,A/'plan.json',O/'host']+[Path(x) for x in cmd if x.endswith('.o')]
res={'worker_id':'067','status':'passed_bounded_state_audit' if r.returncode==0 else 'failed','commands':[cmd,[str(O/'host')]],'build_exit':b.returncode,'run_exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'build_diagnostics':b.stderr,'scalar_metrics':json.loads(r.stdout) if r.returncode==0 else {},'failures':[] if r.returncode==0 else [r.stdout+r.stderr],'hashes':{str(p):sha256(p) for p in files if p.is_file()},'limits':['State/control probe only: no audio, CPU clock, listening or hardware claim.','Native macOS contraction-off; no SDK-default or ARM execution.','Uses copied corrected CMSIS wrapper and existing DSP Lab headers, no reusable mechanism added; no extension or patch needed.','Legacy v1 empty-extra state is synthesized from valid current ID/plain entries; not every historical host variant.','State bytes include volatile UI/meters; identity checked for Output ID/plain/normalized fields and lineage, not universal whole-chunk equality.'],'no_jobs':True}
write_json(A/'result.json',res);print(json.dumps({'status':res['status'],'stdout':r.stdout,'stderr':r.stderr}))
