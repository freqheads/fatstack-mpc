"""Bounded model challenge of stoppedV1; no fresh input or plugin output."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import subprocess,json,datetime
HERE=Path(__file__).resolve().parent;STAGE=Path('/private/tmp/fatstack-r4-transparency-span-witness-current');assert not STAGE.exists();STAGE.mkdir();INC=Path('/private/tmp/fatstack-r4-transparency-causal/dsp-lab/src/dsp_lab/include');SRC=HERE/'transparency_span_witness.cpp';GUARD=Path('/private/tmp/fatstack-r4-transparency-causal/src')
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'question':'Can a complete pooled span pass relative-to-peak allowance while its first causal window fails?','amendment':'Prior model witness perturbed−1 and did not test native eligibility; preserve it. New declared diagnostic perturbs0 and explicitly counts last2000prior predicate failures. No budget change.', 'domain':'Actual Fatstack8x composite model, Float inputs from1e-4*exp(.025*n), right*.79, perturb current sample0 bydelta*x0; prefill2400pastframes; pooled−80..63. Model-level reachability, not complete-Core output/route proof.','deltas':[.0001,.0002,.0003,.0004,.0005],'source_sha256':sha256(SRC),'generic_header_sha256':sha256(INC/'dsp_lab/runtime_lti_variation_guard.hpp'),'guardband_sha256':sha256(GUARD/'GuardbandCoefficients.h'),'limits':'No metric-budget changes, no CPU/fidelity/hearing claim, no candidate capture.'};write_json(HERE/'transparency-span-witness-plan.json',plan);result={'plan_sha256':sha256(HERE/'transparency-span-witness-plan.json'),'commands':[],'rows':[]}
try:
 for policy in ['off','sdkdefault']:
  commands=[['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(INC),'-I'+str(GUARD),*(['-ffp-contract=off','-fno-fast-math']if policy=='off'else[]),str(SRC),'-o',str(STAGE/policy)],[str(STAGE/policy)]]
  for cmd in commands:
   p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});assert p.returncode==0,p.stderr
  result['rows'] += [dict(policy=policy,**json.loads(line))for line in p.stdout.splitlines()]
 result['counterexamples']=sum(r['prior_2000_rejections']==0 and not r['own_allows']and r['pooled_allows']for r in result['rows']);result['status']='complete'
finally:write_json(HERE/'results/transparency-span-witness.json',result)
print(result.get('counterexamples'))
