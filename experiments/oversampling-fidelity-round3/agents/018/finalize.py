"""Retain private proposal patch, scalar provenance and original solver failure."""
from pathlib import Path
import sys,json,difflib,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-018');STAGE=TMP/'dsp-lab'
sys.path.insert(0,str(STAGE/'src'))
from dsp_lab.provenance import sha256,write_json
files=['src/dsp_lab/minimax_fir.py','docs/MINIMAX_FIR_018.md','tests/test_minimax_fir_018.py']
patch=''.join(''.join(difflib.unified_diff([], (STAGE/p).read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+p)) for p in files)
(HERE/'dsp-lab.patch').write_text(patch)
r=json.loads((HERE/'result.json').read_text())
inputs={}
with np.load(TMP/'records.npz') as arrays:
 for name in arrays.files:
  if name.endswith('_input'):
   x=arrays[name];inputs[name]={'sha256_float64_c_bytes':hashlib.sha256(x.tobytes(order='C')).hexdigest(),'shape':list(x.shape),'dtype':str(x.dtype)}
write_json(HERE/'input-manifest.json',inputs)
r['input_hashes']=inputs
r['behavioral_test_command']='PYTHONPATH=/private/tmp/fatstack-r3-018/dsp-lab/src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python -m unittest discover -s /private/tmp/fatstack-r3-018/dsp-lab/tests -p test_minimax_fir_018.py -v'
r['behavioral_test_result']={'tests':3,'status':'pass','log':str(TMP/'contracts.log'),'scope':'Affected API only; package full suite/build not run'}
r['retained_infrastructure_failure']={'test':'test_explicit_compensation_target','original_result':'RuntimeError: (HiGHS Status 0: Not Set)','change':'Disable HiGHS presolve, retain1e-9 feasibility tolerances; no design target or acceptance threshold changed','all_three_original_design_scalars':str(HERE/'design-with-presolve.json'),'final_full_probe_rerun':True}
r['full_failures'].append({'gate':'initial_shared_api_nonunity_target_behavioral_test','original_failure':'HiGHS presolve Status0: Not Set','resolved':True,'final_behavioral_status':'3/3 pass'})
r['full_failure_accounting']={'filter_gate_failures':len(r['full_failures'])-1,'nonlinear_adverse_diagnostic_cases':len(r['quality_over1x_adverse_diagnostics']),'resolved_infrastructure_failures':1,'nonlinear_tolerance':'No approved nonlinear pass/fail tolerance; adverse quality-over1x diagnostics retained separately and in nonlinear_cases'}
r['shared_dependency_provenance']={'source_tree':'/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab','stage':str(STAGE),'policy':'Source module hashes retained; no Git operations or shared modifications','requirement_pin':Path('requirements-dsp-lab.txt').read_text().strip()}
r['commands'].append('/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/018/finalize.py')
r['commands'].append(r['behavioral_test_command'])
for p in [*(STAGE/x for x in files),HERE/'dsp-lab.patch',HERE/'input-manifest.json',HERE/'design-with-presolve.json',HERE/'README.md',HERE/'finalize.py',TMP/'run-final.log',TMP/'contracts.log',Path('requirements-dsp-lab.txt')]:r['hashes'][str(p.resolve())]=sha256(p)
r['artifacts']['shared_patch']=str(HERE/'dsp-lab.patch')
write_json(HERE/'result.json',r)
print(json.dumps({'status':r['status'],'primary':r['variants'][0]['scalar_metrics'],'failure_accounting':r['full_failure_accounting'],'improvement_over1x_db_range':[min(c['improvement_over1x_db'] for c in r['nonlinear_cases']),max(c['improvement_over1x_db'] for c in r['nonlinear_cases'])]},indent=2))
