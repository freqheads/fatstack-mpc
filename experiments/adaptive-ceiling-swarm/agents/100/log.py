import json,pathlib,sys,datetime
p=pathlib.Path(__file__).with_name('launches.json');d=json.loads(p.read_text())
for i in sys.argv[1].split(','):
 for x in d['launches']:
  if x['worker_id']==i:x.update(status='completed',result='agents/'+i+'/result.json',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for i in sys.argv[2].split(','):
 if not i:continue
 assert i in d['queue'],i
 d['queue'].remove(i);d['launches'].append({'worker_id':i,'canonical_agent_name':'/root/swarm_100_coordinator/worker'+i,'status':'running','launched_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
p.write_text(json.dumps(d,indent=2)+'\n')
print('completed',sum(x['status']=='completed' for x in d['launches']),'launched',len(d['launches']),'queued',len(d['queue']))
