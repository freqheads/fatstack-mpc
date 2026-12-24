"""Round-four study-specific worker accounting; no process or measurement framework."""
from pathlib import Path
import json,hashlib,datetime
study=Path(__file__).resolve().parents[2]
p=study/'agents/100/launches.json'
launches=json.loads(p.read_text())
tasks=json.loads((study/'tasks.json').read_text())
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
coordinator_file=study/'agents/100/result.json'
coordinator_complete=coordinator_file.exists() and json.loads(coordinator_file.read_text()).get('status')=='complete'
for row in launches:
 result=study/row['result_path']
 if result.exists():
  row['artifact_available']=True
  row['result_sha256']=hashlib.sha256(result.read_bytes()).hexdigest()
p.write_text(json.dumps(launches,indent=2)+'\n')
lines=['# Round-four actual worker table','','Assignments are packages, not independent algorithms or listening trials.','', '| ID | Actual canonical name | Status | Assignment kind | Result |','| --- | --- | --- | --- | --- |']
by={x['id']:x for x in launches}
for task in tasks['tasks']:
 row=by.get(task['id'],{})
 lines.append('| '+ ' | '.join([task['id'],row.get('canonical_name','/root/r4_swarm_coordinator' if task['id']=='100' else 'not launched'),('finished' if task['id']=='100' and coordinator_complete else row.get('status',task['status'])),task['kind'],f"[result](../{task['id']}/result.json)" if (study/task['result']).exists() else 'pending'])+' |')
(study/'agents/100/WORKERS.md').write_text('\n'.join(lines)+'\n')
index=[]
for f in sorted((study/'agents').rglob('*')):
 if f.is_file() and f.name not in ['source-hash-index.json','accounting.json','launches.json','WORKERS.md']:
  index.append(dict(path=str(f.relative_to(study)),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
(study/'agents/100/source-hash-index.json').write_text(json.dumps(dict(generated_utc=now,scope='worker-owned retained files only; source locks and CPU protocols remain separate',files=index),indent=2)+'\n')
(study/'agents/100/accounting.json').write_text(json.dumps(dict(generated_utc=now,actual_children_launched=len(launches),canonical_names_unique=len({x['canonical_name'] for x in launches})==len(launches),ids_unique=len(by)==len(launches),finished=sum(x['status']=='finished' for x in launches),assignments=len(tasks['tasks']),coordinator_completed=coordinator_complete,actual_workers_completed=sum(x['status']=='finished' for x in launches)+int(coordinator_complete),coordinator_actual_name='/root/r4_swarm_coordinator',kinds={k:sum(x['kind']==k for x in tasks['tasks']) for k in sorted({x['kind'] for x in tasks['tasks']})}),indent=2)+'\n')
