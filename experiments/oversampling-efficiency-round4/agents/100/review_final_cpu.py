"""Round-four final timing protocol/command audit, with no clocks or new DSP."""
from pathlib import Path
from itertools import product
import json,datetime,statistics
from dsp_lab.provenance import sha256
study=Path(__file__).resolve().parents[2];coord=study/'coordinator';root=study.parents[1];errors=[];files=[];allrows=[];input_hashes={};quality_records=[]
def require(ok,text):
 if not ok:errors.append(text)
locksha=sha256(coord/'final-source-lock.json');freshsha=sha256(coord/'results/fresh-holdout.json');primary=coord/'final-cpu-plan.json';supplement=coord/'final-cpu-fixed1x-plan.json'
for protocol in [primary,supplement]:
 plan=json.loads(protocol.read_text());require(plan['source_lock_sha256']==locksha,str(protocol)+' lock binding');require(plan['adapter_sha256']==sha256(coord/'cpu_final.py'),str(protocol)+' adapter')
 if protocol==primary:
  require(plan['fresh_report_sha256']==freshsha,'primary fresh binding');require(plan['recipe_sha256']==sha256(coord/'final_cpu_run.py'),'primary recipe')
 else:
  require(plan['primary_plan_sha256']==sha256(primary),'supplement primary binding');require(plan['primary_results_sha256']==sha256(coord/'results/final-cpu-run.json'),'supplement primary results binding')
 execution=json.loads((coord/'results'/('final-cpu-run.json'if protocol==primary else'final-cpu-fixed1x.json')).read_text());require(execution['status']=='complete'and execution['plan_sha256']==sha256(protocol),'execution plan binding');require(all(r['exit']==0 for r in execution['commands']),'execution command exits')
 for entry in plan['commands']:
  cpu_path=Path(entry['output'])/'cpu.json';data=json.loads(cpu_path.read_text());args=entry['argv'];ceiling=args[args.index('--ceilings')+1];baselines=args[args.index('--baselines')+1:args.index('--pairs')];scope=entry['scope'];cases=data['cases']
  require(data['status']=='complete',str(cpu_path)+' status');require(data['final_source_lock_sha256']==locksha,str(cpu_path)+' source lock');require(len(cases)==entry['comparisons'],str(cpu_path)+' case count')
  expected=set(product(['long','support'],['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'],[128,511],[ceiling],baselines))
  got=[tuple(r[k]for k in ['candidate','workload','block','ceiling','baseline'])for r in cases];require(set(got)==expected and len(set(got))==len(got),str(cpu_path)+' tuple closure')
  for name,record in data['binaries'].items():require(sha256(record['path'])==record['sha256'],str(cpu_path)+' binary '+name)
  quality=json.loads((cpu_path.parent/'quality.json').read_text());require(quality['status']=='complete',str(cpu_path)+' quality status')
  for qr in quality['cases']:
   qm=qr['metrics'];qs=(qm['residual_rms_dbfs']<=-70 and qm['residual_peak_dbfs']<=-45 and qm['worst_10ms_residual_rms_dbfs']<=-55 and(qm['reference']['rms_dbfs']<=-80 or qm['snr_db'] is not None and qm['snr_db']>=60));require(qs==qm['screen_pass'],'CPU ownfixed screen calculation');require(qm['original_frames']==qm['compared_frames']and qm['candidate_offset_frames']==0 and qm['normalization']=='none','CPU full record metrics');quality_records.append(dict(path=str(cpu_path.parent/'quality.json'),candidate=qr['candidate'],workload=qr['workload'],block=qr['block'],ceiling=qr['ceiling'],screen_pass=qs,word_exact=qm['unequal_float_words']==0))
  host=data['binaries']['host']['path'];require(host==args[args.index('--host')+1],str(cpu_path)+' host plan')
  if scope=='historical':
   require(data['host_source_sha256']==sha256(root/'experiments/stable-oversampling/auto_host.cpp'),'historical actual TU');require(data['host_included_base_sha256']==sha256(root/'experiments/adaptive-oversampling/host.cpp'),'historical included base')
  else:require(data['host_source_sha256']==sha256(coord/'process_call_host_final.cpp'),'supplemental host source')
  for row in cases:
   name=str(cpu_path)+str(tuple(row[k]for k in ['candidate','workload','block','ceiling','baseline']));require(row['timing']['pair_count']==len(row['timing']['pairs'])==4,name+' four pairs')
   workload=row['workload'];require(workload not in input_hashes or input_hashes[workload]==row['input_sha256'],name+' stable input');input_hashes[workload]=row['input_sha256']
   factor_code={'1x':0,'2x':1,'4x':2,'8x':3};baseline=row['baseline'];reference_key='released' if baseline=='released1x' else 'parent' if baseline=='parent' else row['candidate']+':fixed';reference_factor=0 if baseline=='released1x' else factor_code[row['ceiling']] if baseline=='parent' else factor_code[baseline]
   ratios=[]
   for pair in row['timing']['pairs']:
    metadata=pair['metadata'];require(metadata['order']==(['reference','candidate']if pair['pair_index']%2==0 else['candidate','reference']),name+' alternating order')
    for role,binary_key,code in [('candidate',row['candidate'],factor_code[row['ceiling']]),('reference',reference_key,reference_factor)]:
     cmd=metadata[role+'_command'];require(cmd[:3]==[host,'benchmark',data['binaries'][binary_key]['path']],name+' '+role+' binary');require(cmd[3]=='48000'and int(cmd[4])==row['block'] and int(cmd[8])==code and cmd[9]=='0',name+' '+role+' rate/block/factor/AutoGain');require([float(v)for v in cmd[5:8]]==row['controls'],name+' '+role+' physical controls');require(int(cmd[-1])==pair[role]['iterations']and pair[role]['iterations']>0,name+' '+role+' iterations')
    ratios.append((pair['candidate']['cpu_seconds']/pair['candidate']['iterations'])/(pair['reference']['cpu_seconds']/pair['reference']['iterations']))
   allrows.append(dict(scope=scope,candidate=row['candidate'],workload=workload,block=row['block'],ceiling=row['ceiling'],baseline=baseline,median_ratio=statistics.median(ratios),four_ratios=ratios))
  files.append(dict(path=str(cpu_path.relative_to(study)),sha256=sha256(cpu_path),cases=len(cases),pairs=sum(len(r['timing']['pairs'])for r in cases)))
summary=[]
for scope,candidate,ceiling,baseline,workload in sorted({tuple(r[k]for k in ['scope','candidate','ceiling','baseline','workload'])for r in allrows}):
 ratios=[r['median_ratio']for r in allrows if tuple(r[k]for k in ['scope','candidate','ceiling','baseline','workload'])==(scope,candidate,ceiling,baseline,workload)]
 summary.append(dict(scope=scope,candidate=candidate,ceiling=ceiling,baseline=baseline,workload=workload,minimum=min(ratios),maximum=max(ratios)))
require(len(files)==10 and len(allrows)==600 and sum(x['pairs']for x in files)==2400,'final10files600cases2400pairs')
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Independent retained final protocol/command/binary audit and raw paired CPU recomputation; no clocks',files=files,rows=allrows,summary=summary,quality_records=quality_records,quality_summary=dict(records=len(quality_records),unique_cases=len({tuple(r[k]for k in ['candidate','workload','block','ceiling'])for r in quality_records}),screen_passes=sum(r['screen_pass']for r in quality_records),word_exact=sum(r['word_exact']for r in quality_records)),errors=errors,pass_all=not errors,limits=['Four alternating pairs do not provide a universal deadline or machine-wide exclusivity.','Scope ranges span callbacks, not confidence intervals.','Historical host-processing and supplemental process-call costs are separate, with no subtraction.','Checksum may include stale partial suffix and is an optimizer/finite guard, not complete waveform verification.','Fixed comparators are current limiter-only topology; parent is the earlier unsafe-tail prototype.'])
Path(__file__).with_name('final-cpu-review.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(files=len(files),cases=len(allrows),pairs=sum(x['pairs']for x in files),errors=len(errors),first_errors=errors[:3])))
