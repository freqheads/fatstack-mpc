"""Extend worker004 actual forced-route evidence; run after run.py."""
import json,subprocess
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;TMP=Path('/private/tmp/fatstack-r3-004')
r=json.loads((HERE/'result.json').read_text());records=[]
for mode in ['fixed','adaptive']:
 c=next(c for c in r['commands'] if '-dynamiclib' in c and c[c.index('-o')+1]==str(TMP/(mode+'.dylib')))[:]
 c=[v for v in c if v not in ['-shared','-dynamiclib','-fPIC']];c[c.index(str(TMP/'src/Fatstack.cpp'))]=str(HERE/'routes.cpp');c[c.index('-o')+1]=str(TMP/('routes-'+mode));r['commands'].append(c)
 p=subprocess.run(c,capture_output=True,text=True);record={'mode':mode,'build_returncode':p.returncode,'build_stdout':p.stdout,'build_stderr':p.stderr}
 if p.returncode:r['full_failures'].append(record)
 else:
  cmd=[c[c.index('-o')+1]];r['commands'].append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);record.update({'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'binary_sha256':sha256(Path(cmd[0]))})
  if p.returncode:r['full_failures'].append(record)
  try:record['metrics']=json.loads(p.stdout)
  except json.JSONDecodeError:pass
 records.append(record)
r['forced_routes']=records;r['scalar_metrics']['forced_route_cases']=sum(len(v.get('metrics',{}).get('cases',[]))for v in records)
r['scalar_metrics']['forced_route_passes']=sum(z['pass']for v in records for z in v.get('metrics',{}).get('cases',[]))
r['recipe_hashes']={str(p):sha256(p)for p in [HERE/'run.py',Path(__file__),HERE/'routes.cpp']}
r['status']='bounded_native_pass' if not r['full_failures']else 'bounded_native_failures_retained'
write_json(HERE/'result.json',r);print(r['scalar_metrics']);print('failures',len(r['full_failures']))
