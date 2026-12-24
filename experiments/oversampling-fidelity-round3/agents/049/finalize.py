from pathlib import Path
import json,hashlib,difflib
A=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-fidelity-round3/agents/049');O=Path('/private/tmp/fatstack-r3-049');p=A/'result.json';d=json.loads(p.read_text());summary=[]
labels={1:'cmsis_state_copy_bytes',2:'cmsis_reset_calls',3:'cmsis_reset_zero_bytes',4:'cmsis_input_bytes',5:'cmsis_history_copy_bytes_model',6:'polyphase_output_samples',7:'scalar_history_shift_bytes',8:'sparse_signal_copy_bytes',9:'composition_reset_calls',10:'composition_reset_zero_bytes',11:'fallback_base_frames',12:'omitted_residual_samples',13:'composition_frames',14:'event_signal_copy_bytes',15:'event_reset_calls',16:'event_reset_zero_bytes',17:'event_push_calls',18:'nonzero_events',19:'event_coefficient_macs',20:'warm_requests',21:'priming_replay_frames',22:'mono_shared_frames',23:'mono_output_copy_bytes',24:'island_reset_calls',25:'unclipped_array_copy_bytes'}
for c in ['sparse','guardband']:
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']:
  sections={'cold':{},'warm':{}};section='cold'
  for line in (A/(c+'-'+w+'.counts.txt')).read_text().splitlines():
   if line in ('COLD','WARM'):section=line.lower()
   elif line.startswith('R49 '):
    _,i,v=line.split();sections[section][int(i)]=int(v)
  row={'candidate':c,'workload':w}
  for section,counts in sections.items():
   row[section]={labels[i]:v for i,v in counts.items() if i in labels}
   row[section]['cmsis_call_input_sizes']={str(i-100):v for i,v in counts.items() if 100<=i<1000}
   row[section]['polyphase_up_base_input_sizes']={str(i-1000):v for i,v in counts.items() if 1000<=i<2000}
   row[section]['scalar_dot_sizes']={str(i-2000):v for i,v in counts.items() if 2000<=i<3000}
  summary.append(row)
d['work_summary']=summary;d['summary']={'exact_preservation_records':sum(r['exact'] for r in d['scalar_metrics']),'records':len(d['scalar_metrics'])}
d['conclusion']='For captured busy/change8x records, U still uses64-base-frame blocks. Sparse044 replaces CMSIS D512 with per-base-frame G65 and sparse-event work plus over1.2GB explicit scalar history shifts per busy warm record. These executed source operations identify a changed execution target; they do not assign the measured CPU loss among instructions.'
d['limitations']+=['Only selected8x,48k,128 callbacks; original4+mono inputs and event schedule. Not exhaustive factors/rates/callbacks.','All processing before first callback is excluded: setup/configuration resets are deliberately excluded. Cold means first callback, warm means subsequent callbacks, not guaranteed steady state.','Upstream core/detector/history ring and ordinary final output copies remain present in both binaries but are not all instrumented. No complete memory traffic or total instruction accounting.','Input byte counter and modeled CMSIS history bytes describe logical elements at executed wrapper calls, not cache or NEON memory transactions.','Original044 versus guardband remains numerically nonexact as recorded by044; this report only proves instrumentation preservation within each candidate.','First host compile lacked libc++ include path; corrected explicit local SDK include, successful final commands retained. Initial short shell timeout terminated first build attempt before evidence capture.']
for root in [O/'sparse',O/'guardband']:
 for path in [*root.joinpath('src').glob('*'),*root.joinpath('dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')]:
  if path.is_file():d['hashes'][str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
d['artifacts']['raw_float32_records']=str(O)+'/{candidate}-{workload}-{original|instrumented}.f32';d['artifacts']['counter_contract']=str(A/'README.md')
p.write_text(json.dumps(d,indent=2)+'\n')
header=(O/'sparse/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_operation_counters.hpp').read_text();patch=A/'instrumentation.patch';patch.write_text(patch.read_text()+''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='runtime_operation_counters.hpp')))
