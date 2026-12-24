"""Record this study's actual tool-returned worker names and completion reports."""
import sys,json,datetime
from pathlib import Path
p=Path(__file__).with_name('launches.json'); rows=json.loads(p.read_text());now=datetime.datetime.now(datetime.timezone.utc).isoformat()
action,worker=sys.argv[1:3]
if action=='launch':
 assert not any(x['id']==worker for x in rows)
 rows.append(dict(id=worker,canonical_name=sys.argv[3],launched_utc=now,status='running',result_path=f'agents/{worker}/result.json'))
elif action=='finish':
 row=next(x for x in rows if x['id']==worker);row.update(status='finished',finished_utc=now,result_summary=sys.argv[3])
else:raise ValueError(action)
p.write_text(json.dumps(rows,indent=2)+'\n')
