"""Prospective Fatstack ABI-specific supplemental boundary qualification; no clocks."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
import subprocess,json,sys,datetime,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=Path('/private/tmp/fatstack-r4-process-host-trace');assert not STAGE.exists();STAGE.mkdir()
sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
plugin=Path('/private/tmp/fatstack-r4-001/off/adaptive.dylib');historical=Path('/private/tmp/fatstack-stable-island-final/host')
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Supplemental prepacked process call+cursor, historical comparator retained; no subtraction. Vector starts16-byte aligned in both, no claims of same64byte cacheline offset. Fixed policies0-3; no events.3full clip warmups+64callbacks preserve timing schedule.','inputs':'full existing original four workloads','rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'policies':[0,1,2,3],'source_hashes':{'host':sha256(HERE/'process_call_host.cpp'),'included_historical':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),'recipe':sha256(Path(__file__))},'plugin':{'path':str(plugin),'sha256':sha256(plugin)},'historical':{'path':str(historical),'sha256':sha256(historical)},'acceptance':'All full stereo words exact; input immutability runtime assertions, fixed factor readback, partial count+wrap schedule. No CPU measurements in this qualification.'}
write_json(HERE/'process-host-plan.json',plan)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I'+str(get_include()),str(HERE/'process_call_host.cpp'),'-o',str(STAGE/'host')]
p=subprocess.run(cmd,capture_output=True,text=True);result={'status':'running','command':cmd,'build_exit':p.returncode,'stderr':p.stderr,'plan_sha256':sha256(HERE/'process-host-plan.json'),'cases':[]};write_json(HERE/'results/process-host.json',result);assert p.returncode==0,p.stderr
try:
 for rate in plan['rates']:
  for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
   x,controls=recipe.workload(name,rate)
   for block in plan['blocks']:
    for policy in plan['policies']:
     outputs=[]
     for host in [historical,STAGE/'host']:
      cmd=[str(host),'render',str(plugin),str(rate),str(block),*map(str,controls),str(policy),'0',str(len(x)),'1',str(STAGE/'trace.json')] 
      p=subprocess.run(cmd,input=x.tobytes(),capture_output=True);assert p.returncode==0,p.stderr
      outputs.append(p.stdout)
      trace=json.loads((STAGE/'trace.json').read_text());assert sum(trace['mode_frames'])==len(x)
      assert trace['mode_frames'][policy]==len(x)
     result['cases'].append({'rate':rate,'name':name,'block':block,'policy':policy,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'exact':outputs[0]==outputs[1],'output_hashes':[hashlib.sha256(o).hexdigest()for o in outputs]})
   write_json(HERE/'results/process-host.json',result)
  print(rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'exact':sum(c['exact']for c in result['cases'])};result['host_sha256']=sha256(STAGE/'host')
finally:write_json(HERE/'results/process-host.json',result)
print(result.get('summary'),flush=True)
