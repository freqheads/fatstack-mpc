from pathlib import Path
import json,subprocess
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;R=A.parents[1];T=Path('/private/tmp/fatstack-r4-083')
base=json.loads((R.parent/'oversampling-fidelity-round3/coordinator/results/balanced.json').read_text())['commands']
c=next(c for c in base if any(v.endswith('/sdk-test.cpp') for v in c))
c=[str(A/'probe.cpp') if v.endswith('/sdk-test.cpp') else str(T/'probe') if v=='/private/tmp/fatstack-r3-balanced/test' else v.replace('/private/tmp/fatstack-r3-balanced/dsp-lab/','/private/tmp/fatstack-r3-post-balanced/dsp-lab/') for v in c]
paths=[A/'probe.cpp',A/'run.py']+list((T/'src').glob('*'))+list(Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp'))+[Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework/mpc_plugin.h')]+[Path(v) for v in c if v.endswith('.o')]
plan={'worker_id':'083','source_hashes':{str(p):sha256(p) for p in paths if p.is_file()},'commands':[c,[str(T/'probe')]],'rates':[8000,44100,48000,96000,192000],'selected_factor':2,'stimulus':'quiet .001 stereo-opposed, one hot4 sample at90, quarter-second hold plus900; each rate reset; direct island captures count1','policy':'contraction off; no fast math; no CPU clocks'}
(A/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
b=subprocess.run(c,capture_output=True,text=True);(T/'build.log').write_text(b.stdout+b.stderr)
r=subprocess.run([str(T/'probe')],capture_output=True,text=True) if b.returncode==0 else b
(T/'run.log').write_text(r.stdout+r.stderr)
result={**plan,'status':'passed_bounded_contract' if not r.returncode else 'failed','build_exit':b.returncode,'run_exit':r.returncode,'scalars':json.loads(r.stdout) if not r.returncode else {},'failures':[] if not r.returncode else [r.stderr], 'limits':['Routes1 and4 mean 2x FIR and native linear shortcut tagged for2x ceiling; counter bin1 conflates them.','Direct island capture proves routing, not complete plugin audio fidelity or callback partition invariance.','Actual SDK lineage tested sequentially at48k/128; parameter-only restores cannot identify old projects.','Direct internalLoadState negative reproduces wrong lineage; custom dispatcher staging is required.','No full source reset after concurrent state mutation, SDK-default arithmetic, ARM, MPC, CPU or listening claim.','Prior8k Color,44.1k startup and HF response failures remain; no acceptance threshold changed.'],'binary_sha256':sha256(T/'probe') if (T/'probe').exists() else None}
(A/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['scalars']));print(b.returncode,r.returncode)
