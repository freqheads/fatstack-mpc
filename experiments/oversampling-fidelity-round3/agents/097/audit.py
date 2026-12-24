"""Post-capture scalar audit; no rendering, mutation, fitting or deletion."""
import json,pathlib,collections,hashlib,importlib.util
import numpy as np
from dsp_lab.provenance import sha256,write_json
H=pathlib.Path(__file__).resolve().parent;P=H.parents[1];T=pathlib.Path('/private/tmp/fatstack-r3-097');assert(H/'result.json').exists()
L=json.loads((H/'LOCK.json').read_text());M=json.loads((P/'agents/076/manifest.json').read_text());manifest=json.loads((T/'output-manifest.json').read_text());byid={r['id']:r for r in manifest}
# Supplemental scalar-only callback consistency; no FFT or new acceptance gate.
counts=collections.Counter();failures=[];summary=collections.defaultdict(lambda:collections.Counter());metricfile=T/'partition-metrics.jsonl'
with metricfile.open('w')as out:
 for c in M['cases']:
  for name in L['candidate_names']:
   for mode in ['default','fixed','adaptive']:
    for f in range(4):
     label=c['id']+'__'+name+'-'+mode;key=label+'__b1__f'+str(f);a=np.fromfile(byid[key]['path'],dtype='<f4').reshape(-1,2)
     for b in [37,128,511]:
      key2=label+'__b'+str(b)+'__f'+str(f);z=np.fromfile(byid[key2]['path'],dtype='<f4').reshape(-1,2);delta=z.astype(np.float64)-a.astype(np.float64);m={'unequal_float_words':int(np.count_nonzero(a.view(np.uint32)!=z.view(np.uint32))),'residual_rms':float(np.sqrt(np.mean(delta*delta))),'residual_peak':float(np.max(np.abs(delta)))};r={'case':c['id'],'candidate':name,'mode':mode,'factor':2**f,'reference_callback':1,'candidate_callback':b,'metrics':m};out.write(json.dumps(r)+'\n');counts['comparisons']+=1;counts['word_exact']+=m['unequal_float_words']==0;summary[name][mode+':records']+=1;summary[name][mode+':word_exact']+=m['unequal_float_words']==0;
      if m['unequal_float_words']:failures.append(r)
write_json(H/'partition-nonexact.json',failures);write_json(H/'partition-summary.json',{'scope':'Supplemental callback1 versus37/128/511 comparison from already complete frozen outputs; scalar RMS/peak/word counts only; no FFT and no new acceptance criterion. Not a fidelity oracle.','counts':dict(counts),'candidates':{k:dict(v)for k,v in summary.items()},'metrics':str(metricfile),'metrics_sha256':sha256(metricfile),'full_failures':'partition-nonexact.json'})
# Only derived arrays; no traces, scalars, inputs, locks or source in cleanup inventory.
arrays=[];array_hash_failures=[];trace_failures=[]
for r in manifest:
 actual=sha256(r['path'])
 if actual!=r['sha256']:array_hash_failures.append(r['id'])
 arrays.append({'path':r['path'],'bytes':pathlib.Path(r['path']).stat().st_size,'sha256':actual})
 trace=json.loads(pathlib.Path(r['trace_path']).read_text());caseid=r['id'].split('__')[0];case=next(c for c in M['cases']if c['id']==caseid)
 expected=[int(np.floor(t*case['sample_rate']))for t in [.125,.431,.733,1.031]]if case['kind']=='color_controls'else[]
 if trace['latency']!=32 or [e['sample']for e in trace['events']]!=expected:trace_failures.append(r['id'])
write_json(H/'raw-integrity.json',{'array_hash_failures':array_hash_failures,'trace_event_or_latency_failures':trace_failures,'arrays_rehashed':len(arrays),'traces_checked':len(manifest)})
assert not array_hash_failures and not trace_failures

first=T/'first-output.f32'
if first.exists():arrays.append({'path':str(first),'bytes':first.stat().st_size,'sha256':sha256(first),'scope':'initial successful post-GO smoke record; same frozen input and locked host'})
write_json(H/'derived-output-inventory.json',{'scope':'ONLY worker097 newly generated derived output arrays. No deletion performed. Frozen076inputs,source,locks,scalar metrics,traces,failures excluded.','count':len(arrays),'total_bytes':sum(r['bytes']for r in arrays),'outputs':arrays})
changed=[]
for r in L['candidates']:
 for path in [r['binary'],r['translation_unit'],*r['active_dependency_paths'],*r['link_objects']]:
  expected=L['file_sha256'][str(pathlib.Path(path).resolve())]
  if sha256(path)!=expected:changed.append(path)
counts2=collections.defaultdict(lambda:collections.Counter())
with(T/'metrics.jsonl').open()as inp:
 for line in inp:
  r=json.loads(line);k=(r['candidate'],r['comparison']);counts2[k]['records']+=1;counts2[k]['passes']+=r['metrics']['screen_pass'];counts2[k]['word_exact']+=r['metrics']['unequal_float_words']==0
write_json(H/'candidate-summary.json',[{'candidate':k[0],'comparison':k[1],**dict(v)}for k,v in counts2.items()])
result=json.loads((H/'result.json').read_text());result['post_capture_audit']={'changed_frozen_candidate_paths':sorted(set(changed)),'partition_summary':'partition-summary.json','candidate_summary':'candidate-summary.json','derived_output_inventory':'derived-output-inventory.json','derived_output_inventory_sha256':sha256(H/'derived-output-inventory.json'),'derived_output_arrays':len(arrays),'derived_output_bytes':sum(r['bytes']for r in arrays),'audit_recipe_sha256':sha256(__file__),'first_successful_post_GO_smoke_record':{'receipt':str(T/'first-attempt.json'),'sha256':sha256(T/'first-attempt.json')},'full_output_hash_revalidation':'Every complete output rehashed after capture; every trace event schedule and32delay checked. See raw-integrity.json. Candidate source/header/binary identities rechecked after capture.'};write_json(H/'result.json',result);assert not changed,changed
print(json.dumps({'partition':dict(counts),'derived_arrays':len(arrays),'bytes':sum(r['bytes']for r in arrays),'changed_candidate_paths':changed}))
