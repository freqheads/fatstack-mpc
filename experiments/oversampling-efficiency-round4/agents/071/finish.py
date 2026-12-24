from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent
p=json.loads((H/'result.json').read_text())
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
files=['/private/tmp/fatstack-r4-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp','/private/tmp/fatstack-r4-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir.hpp','/private/tmp/fatstack-r4-001/src/Fatstack.cpp']
p['call_boundary']={'files':[{'path':f,'sha256':sha(f),'evidence':[{'line':i+1,'text':s}for i,s in enumerate(Path(f).read_text().splitlines())if 'arm_fir_f' in s or 'arm_fir_decimate_f' in s or 'runtime_cmsis_fir' in s]}for f in files],'interpretation':'Header-inlined adapters call separately compiled C arm_fir/decimate symbols; source compiler switches at final wrapper link do not recompile the linked .o arithmetic. Recorded commands contain .o files and no LTO flag. Explicit vendor intrinsics remain governed by vendor source, not disabled by an implicit contraction switch.'}
cmd=['nm','-u','/private/tmp/fatstack-r4-001/sdkdefault/adaptive.dylib']
r=subprocess.run(cmd,capture_output=True,text=True)
p['call_boundary']['nm']={'argv':cmd,'returncode':r.returncode,'stderr':r.stderr,'arm_fir_undefined':[s for s in r.stdout.splitlines()if 'arm_fir' in s],'note':'Absence of unresolved vendor names is link closure only, not arithmetic parity.'}
p['reproduction']=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/071/probe.py','/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/071/finish.py']
p['reproduction_note']='probe.py requires the owned temporary stage not to exist; preserve existing evidence and select a fresh path for a new run. No stage deletion is automatic.'
p['artifact_hashes']={f.name:sha(f)for f in [H/'probe.py',H/'finish.py',H/'LOCK.json',H/'dsp-lab-policy-probe.patch']}
(H/'result.json').write_text(json.dumps(p,indent=2)+'\n')
