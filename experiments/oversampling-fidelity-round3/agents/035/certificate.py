"""Plugin-specific application of existing024 envelope, not a new generic API."""
from pathlib import Path
import json,importlib.util,re
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r3-035')
module=Path('/private/tmp/fatstack-r3-024/dsp-lab/src/dsp_lab/phase_residual_bound.py')
spec=importlib.util.spec_from_file_location('existing024',module);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
hsrc=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h');h8=np.array([float.fromhex(v[:-1])for v in re.findall(r'-?0x[\da-f.]+p[+-]\d+f',hsrc.read_text())]);h2=h8[::4]*4;h4=h8[::2]*2
r=json.loads((A/'result.json').read_text());raw=np.load(O/'records.npz');rows=[];arrays={}
for case in r['scalar_metrics']:
 key=case['case'];cap=raw[key+'_capture'];n=len(cap)
 for ch in range(2):
  x=cap[:,ch];k=cap[:,2]
  def knees(f,h):return np.interp(np.arange(n*f+len(h)-1)/f-16,np.arange(n),k,left=k[0],right=k[-1])
  k2=knees(2,h2);k4=knees(4,h4);size=(n*4+2*len(h4)-2+3)//4
  # Original024 certificate timeline; full FIR output tails included.
  g=np.full(size,10**(-.1/20));b,work=m.difference_bound(x,k2,k4,h2,h4,g)
  def oracle(f,h,kh):
   up=np.zeros(n*f);up[::f]=x;v=np.convolve(up,h*f);a=np.abs(v);w=1-kh
   y=np.copysign(np.where(a<=kh,a,kh+w*np.tanh(np.divide(a-kh,w,out=np.zeros_like(a),where=w>0))),v)
   return np.convolve(y,h)[::f]*g
  y2=oracle(2,h2,k2);y4=oracle(4,h4,k4);err=np.abs(y2-y4);safe=b<=1e-4
  arrays[key+f'_ch{ch}_bound']=b;arrays[key+f'_ch{ch}_error']=err
  rows.append({'case':key,'channel':ch,'unity_captured_gain':bool(np.all(cap[:,3]==1)),'constant_knee':bool(np.all(k==k[0])),'threshold':1e-4,'certified_samples':int(safe.sum()),'samples_with_FIR_tails':len(b),'false_safe_samples':int(np.sum(safe&(err>1e-4))),'bound_violations':int(np.sum(err>b+1e-12)),'actual_difference_peak':float(err.max()),'bound_peak':float(b.max()),**work})
np.savez(O/'certificate.npz',**arrays)
r['certificate024']={'status':'applied_to_actual_captured_inputs_float64_analytical_only','records':rows,'module_sha256':sha256(module),'coefficients_sha256':sha256(hsrc),'dense_sha256':sha256(O/'certificate.npz'),'limitations':'Actual captured inputs and controls; analytical024 limiter model, not compiled CMSIS Float32 theorem or engine selector. Includes full FIR model tails.025 synthetic interpolation geometry incompatible; not applied.'}
r['status']='bounded_falsification_complete_no_lower_factor_decisions_observed'
r['conclusion']='Fresh AM/biased cases retain24 of24 primary candidate-reference failures despite4 of4 converged reference checks and exact captured1x reconstruction. These are response/fidelity failures outside guardband, not proven alias-only failures. All12 adaptive-own-fixed comparisons are word-exact and trace shows no lower-factor selection: controller false-safety is not falsified or validated by this cohort. Actual knee-crossing counts0/2145/0/3 invalidate intended near-knee noncrossing premise.024 envelope tested separately on actual captured inputs; no promotion claim.'
r['summary']={'cases':4,'observer_word_exact':sum(v['observed1x_exact']['unequal_float_words']==0 for v in r['scalar_metrics']),'reference_converged':sum(v['reference_convergence']['screen_pass'] for v in r['scalar_metrics']),'candidate_reference_failures':len(r['full_failures']),'adaptive_own_fixed_word_exact':sum(v['unequal_float_words']==0 for row in r['scalar_metrics'] for v in row['adaptive_vs_own_fixed'].values()),'actual_adaptive_switches':sum(v['actual_switches']for k,v in r['selection_traces'].items()if '_adaptive' in k),'certificate_violations':sum(v['bound_violations']for v in rows),'certificate_false_safe':sum(v['false_safe_samples']for v in rows)}
r['hashes']['certificate_script']=sha256(Path(__file__));r['hashes']['capture_baseline_source']=sha256(Path('/private/tmp/fatstack-r2-001/src/FatstackCore.h'));r['hashes']['candidate_source']={str(p):sha256(p)for p in Path('/private/tmp/fatstack-r3-guardband/src').rglob('*')if p.is_file()};r['commands'].append('PYTHONPATH="/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src" /private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__)))
r['limitations']+=['Only48kHz,8192frames,128-frame callbacks;2048-frame zero tail is retained but not asserted as complete upstream IIR decay. No new event/control-automation coverage.','No selector reduction occurred; cannot claim safe or unsafe lower selection.','024 coefficient-product cost already exceeds fixed4 in prior report; no cheapness claim.025 synthetic geometry not transferable.','Secondary desired/alias-sensitive projections descriptive only; no desired harmonic exclusion or alias-exclusive metric. All candidate-reference failures retained without attributing causality.']
write_json(A/'result.json',r)
print(json.dumps(r['summary'],indent=2));print('certificate_certified',sum(v['certified_samples']for v in rows),'total',sum(v['samples_with_FIR_tails']for v in rows))
