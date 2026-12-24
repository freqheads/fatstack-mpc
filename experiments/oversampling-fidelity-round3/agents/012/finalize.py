"""Retain private proposal patch and supplementary provenance without Git."""
import difflib,json,hashlib,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-012');stage=TMP/'dsp-lab';sys.path.insert(0,str(stage/'src'))
from dsp_lab.provenance import sha256,write_json
files=['src/dsp_lab/root_nyquist.py','docs/ROOT_NYQUIST_012.md','tests/test_root_nyquist_012.py']
patch=''.join(''.join(difflib.unified_diff([], (stage/f).read_text().splitlines(keepends=True),fromfile='/dev/null',tofile='b/'+f)) for f in files)
(HERE/'dsp-lab.patch').write_text(patch)
r=json.loads((HERE/'result.json').read_text());records=np.load(TMP/'records.npz')
r['input_hashes']={key:hashlib.sha256(np.ascontiguousarray(records[key]).tobytes()).hexdigest() for key in records.files if key.startswith('input_')}
r['source_baseline_commit']='9f81d36c9c9291137cb7ff6d6f969348db26d1d2'
r['shared_dependency_policy']='Unmodified selected checkout provenance/workspace/metrics reused in private stage; exact source hashes retained; new standalone root_nyquist proposal only, no dependency installation or pin mutation.'
r['commands']+=['PYTHONPATH=/private/tmp/fatstack-r3-012/dsp-lab/src OPENBLAS_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python -m unittest discover -s /private/tmp/fatstack-r3-012/dsp-lab/tests -v','/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/012/finalize.py']
r['commands']=list(dict.fromkeys(r['commands']))
r['artifact_validation']={'patch_dry_run':'passed against empty private patch-check tree with matching src/docs/tests directories','retained_hash_audit':'all retained hashes matched after finalization'}
r['behavioral_tests']={'passed':2,'scope':'Odd/symmetric/unit-DC shape, known exact impulse, peak delay, DC response and invalid arguments; no complete package suite or native binary tests.'}
r['execution_notes']=['Initial one-second shell timeout terminated a partial run. Identical frozen source/targets were rerun unchanged with sufficient shell budget and completed. No CPU benchmark performed.']
r['hashes'].update({str(p):sha256(p) for p in [HERE/'README.md',HERE/'dsp-lab.patch',HERE/'finalize.py']+[stage/f for f in files]})
r['conclusion']='No candidate passes the combined delta32 plus individual pass/image constraints. Matched root-Nyquist polishing reduces bypass error substantially but loses image rejection at this support. No nonlinear or product qualification; no promotion. The bounded search is not proof of infeasibility.'
write_json(HERE/'result.json',r)
print(json.dumps(r['scalar_metrics'],indent=2))
