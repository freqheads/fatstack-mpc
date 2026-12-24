"""Review the explicit combined final-host evidence without changing failed records."""
from pathlib import Path
import json,datetime
from dsp_lab.provenance import sha256
study=Path(__file__).resolve().parents[2];coord=study/'coordinator';p=coord/'results';ready=json.loads((p/'final-process-readiness.json').read_text());positive=json.loads((p/'final-process-host.json').read_text());negative=json.loads((p/'final-process-negatives.json').read_text());checks={}
checks['combined_ready']=ready['status']=='ready_from_explicit_combined_records'
checks['failed_original_preserved']=positive['status']=='failed'
checks['positive_record_binding']=sha256(ready['positive_record']['path'])==ready['positive_record']['sha256']
checks['negative_record_binding']=sha256(ready['negative_supplement']['path'])==ready['negative_supplement']['sha256']
checks['host_binding']=sha256(ready['host']['path'])==ready['host']['sha256']
checks['source_binding']=sha256(coord/'process_call_host_final.cpp')==ready['source_sha256']
checks['positive_plan_binding']=sha256(coord/'final-process-host-plan.json')==positive['plan_sha256']
checks['negative_plan_binding']=sha256(coord/'final-process-negatives-plan.json')==negative['plan_sha256']
checks['72_wrapped_and_render_cases']=len(positive['cases'])==72 and all(r['summary']['verified'] and r['render_exact'] and r['summary']['timing_performed'] is False for r in positive['cases'])
checks['two_specific_negatives']=negative['status']=='complete'and negative['negative_controls_rejected']==2 and {r['name'] for r in negative['negative_controls']}=={'corrupt','partial'} and all(r['exit']!=0 for r in negative['negative_controls'])
checks['specific_rejection_messages']=all(('Wrapped output mismatch' in r['stderr']if r['name']=='corrupt'else'Partial-block schedule mismatch' in r['stderr'])for r in negative['negative_controls'])
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Independent retained final-host evidence audit; no clocks or renders',checks=checks,pass_all=all(checks.values()),limits=ready['limits'],original_failed_status=positive['status'],reason='The original verifier expected a later/more-specific corruption message. Its completed positive cases and separately frozen negative supplement are jointly scoped; original failure is not relabeled.')
Path(__file__).with_name('host-record-review.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['checks']))
