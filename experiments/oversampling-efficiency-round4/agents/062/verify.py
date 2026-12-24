"""FATSTACK round-four named prospective matrix checks; no host or renderer."""
from pathlib import Path
import json,datetime,importlib.util,tempfile
import numpy as np
from dsp_lab import signals,provenance,metrics
from dsp_lab.workspace import audio_workspace
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
STAGE=Path('/private/tmp/fatstack-r4-062')
tempfile.tempdir=str(STAGE)
plan=json.loads((HERE/'PLAN.json').read_text())
lock=json.loads((HERE/'LOCK.json').read_text())
for row in lock['files']:assert provenance.sha256(row['path'])==row['sha256']
rows=[]
for worker,name in zip(['059','060','061'],plan['cases']):
 spec=importlib.util.spec_from_file_location('recipe_'+worker,ROOT/f'agents/{worker}/recipe.py')
 recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 original=json.loads((ROOT/f'agents/{worker}/result.json').read_text())
 original_hashes={x['rate']:x['input_sha256'] for x in original['cases']}
 for rate in plan['rates']:
  result=recipe.workload(rate);x,controls=result[:2]
  # Independently build all named inputs from frozen scalar semantics.
  t=signals.time_axis(rate,plan['frames']);scale=np.empty(plan['frames'],dtype=np.float64)
  if worker=='059':
   scale.fill(.01)
   for start,width in [(2047,1),(4093,31),(8191,127),(12287,511)]:scale[start:start+width]=5.
   fs=((.017,.371,.823),(.029,.433,.917));amps=(.22,.13,.07);dc=(0.,0.)
  elif worker=='060':
   scale.fill(.02);scale[8191:]=-3.
   fs=((.761,.947),(.733,.923));amps=(.21,.11);dc=(.27,-.19)
  else:
   scale.fill(0.);scale[1024:11024]=3.
   fs=((.0031,.613),(.0043,.717));amps=(.36,.17);dc=(0.,0.)
  ys=[]
  for fractions,bias in zip(fs,dc):
   y=signals.tone(t,fractions[0]*(rate/2),amps[0])
   for f,a in zip(fractions[1:],amps[1:]):y=y+signals.tone(t,f*(rate/2),a)
   if worker=='060':y=y+bias
   ys.append(y*scale)
  independent=signals.stereo(*ys).astype('<f4',copy=False);independent[:1024]=0.;independent[-2048:]=0.
  assert np.array_equal(x.view('<u4'),independent.view('<u4'))
  assert x.shape==(16397,2) and x.dtype==np.dtype('<f4')
  assert np.count_nonzero(x[:1024].view('<u4'))==0 and np.count_nonzero(x[-2048:].view('<u4'))==0
  assert all(controls[k]==v for k,v in plan['controls'].items()) and controls['ceiling']==plan['ceilings']
  assert np.isfinite(x).all()
  with audio_workspace() as scratch:
   raw=scratch/'input.f32';x.tofile(raw);digest=provenance.sha256(raw);workspace=Path(scratch)
   assert digest==original_hashes[rate]
  assert not workspace.exists()
  rows.append(dict(case=name,rate=rate,input_sha256=digest,independent_recipe_exact=True,finite_words=int(np.isfinite(x).sum()),peak=float(np.max(np.abs(x))),rms=float(metrics.rms(x,dtype=np.float64)),temporary_workspace_cleaned=True))
N=plan['frames'];events=plan['events'];intended=np.empty(N,dtype=np.int32)
for index,(start,value) in enumerate(events):intended[start:events[index+1][0] if index+1<len(events) else N]=value
partitions=[]
for block in plan['callbacks']:
 # This named-test union is the exact required partition, not a host scheduler.
 callbacks=list(range(0,N,block))+[N]
 edges=sorted(set(callbacks+[start for start,_ in events]))
 observed=np.empty(N,dtype=np.int32);processed=0
 for start,end in zip(edges,edges[1:]):
  assert start==processed and 0<end-start<=block
  value=next(value for event,value in reversed(events) if event<=start)
  observed[start:end]=value;processed=end
 assert processed==N and np.array_equal(observed,intended)
 rounded=np.empty(N,dtype=np.int32)
 rounded_events=[(((start+block-1)//block)*block,value) for start,value in events]
 for index,(start,value) in enumerate(rounded_events):rounded[start:rounded_events[index+1][0] if index+1<len(events) else N]=value
 mismatch=int(np.count_nonzero(rounded!=intended))
 assert mismatch=={1:0,37:43,128:208,511:1950}[block]
 remainder=N%block
 assert (N//block)*block+(remainder or 0)==N
 dropped=remainder if remainder else 0
 if block>1:assert dropped>0
 partitions.append(dict(callback=block,base_callback_count=len(callbacks)-1,split_process_count=len(edges)-1,final_partial_frames=remainder,all_frames_covered_once=True,exact_event_timeline=True,round_up_negative_timeline_differences=mismatch,drop_partial_negative_missing_frames=dropped,events_apply_before_sample=events,partition_sha256_of_json=__import__('hashlib').sha256(json.dumps(edges,separators=(',',':')).encode()).hexdigest()))
# A purely input negative control: omitting 060's clarified timeline is detectable.
spec=importlib.util.spec_from_file_location('negative_recipe',ROOT/'agents/060/recipe.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
x,_=m.workload(48000);wrong=x.copy();wrong[8191:14349]*=np.float32(-.02/3.)
negative_words=int(np.count_nonzero(wrong.view('<u4')!=x.view('<u4')));assert negative_words>0
out=dict(status='complete_matrix_and_input_verification_only',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command='/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/062/verify.py',input_cases=rows,partitions=partitions,independently_verified_inputs=len(rows),base_cells=3*4*4*4,maximum_candidate_slots=3,maximum_records_per_arithmetic_policy=576,maximum_records_two_policies_one_mode=1152,negative_omitted_biased_timeline_word_differences=negative_words,candidate_outputs_rendered=0,retained_audio_files=0,host_semantics_verified=False,control_readback_performed=False,limits=['No host execution: split schedule correctness is an intended contract only; root owns separate prospective host qualification.','Exact final candidate hashes, matched controls and supported native modes require a separate lock before any outputs.','No mutable CPU plan is part of this input/source lock.','No comparison against a quality reference, fidelity-over1x, CPU, listening or MPC hardware claim.','48/96k normalized-frequency inputs can share bytes but processing rates still differ; these are not independent signal realizations.','Existing8kColor/44.1kstartup/passband failures remain open.'],hashes={f:provenance.sha256(HERE/f) for f in ['PLAN.json','LOCK.json','verify.py']})
provenance.write_json(HERE/'result.json',out)
print(json.dumps(dict(inputs=len(rows),partitions=len(partitions),base_cells=192,max_per_policy=576,max_two_policies_one_mode=1152,candidate_outputs=0,retained_audio=0)))
