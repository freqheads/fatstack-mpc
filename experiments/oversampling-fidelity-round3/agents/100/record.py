"""Record observed transitions for this Fatstack round's actual child launches."""
import json,sys
from pathlib import Path
from datetime import datetime,timezone
from dsp_lab.provenance import write_json
OWN=Path(__file__).resolve().parent
p=OWN/'launches.json'
j=json.loads(p.read_text())
for item in sys.argv[1:]:
 parts=item.split(':',2);action,n=parts[:2]
 assert n in {f'{i:03}' for i in range(1,100)}
 if action=='launch':
  name=parts[2]
  assert not any(r['worker_id']==n or r['canonical_agent_name']==name for r in j['launches'])
  j['launches'].append({'worker_id':n,'canonical_agent_name':name,'status':'running','launched_utc':datetime.now(timezone.utc).isoformat()})
 elif action=='complete':
  r=next(r for r in j['launches']if r['worker_id']==n);assert r['status']=='running'
  result=OWN.parent/n/'result.json';assert result.is_file()
  assert json.loads(result.read_text())['worker_id']==n
  r.update(status='completed',completed_utc=datetime.now(timezone.utc).isoformat(),result=f'agents/{n}/result.json')
 else:raise ValueError(action)
write_json(p,j)
print('launches',len(j['launches']),'completed',sum(r['status']=='completed'for r in j['launches']))
