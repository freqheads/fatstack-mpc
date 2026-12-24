"""Prospective diagnostic derivative after complete-record failure reproduction."""
from pathlib import Path
import json,datetime,hashlib
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms
H=Path(__file__).resolve().parent;host=Path('/private/tmp/fatstack-r3-097/host');x=np.load('/private/tmp/fatstack-r3-076/8000-color_controls.npy')
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),prior_results_sha256=sha256(H/'records.json'),reason='Large old-regression residual localizes to tail starting11080; compare declared postfade native result to1x and fixed8 without fitting',matrix={'policies':['off','sdkdefault'],'blocks':[1,511],'routes':['adaptive1x','adaptive8x','fixed8x']},windows=[[0,1000],[1000,9000],[9000,11080],[11080,11592],[11592,12000]],policy_correlation='9000 inputend+80 detectorwindow+2000 hold =>11080;512fade =>11592. These source-derived boundaries are fixed before derivative renders.',limits='Windows are secondary localization diagnostics. Primary complete records unchanged; no hearing/CPU gate or tuning.')
write_json(H/'TAIL-PLAN.json',plan);write_json(H/'TAIL-LOCK.json',{'plan_sha256':sha256(H/'TAIL-PLAN.json'),'script_sha256':sha256(__file__),'host_sha256':sha256(host)})
rows=[]
with audio_workspace()as work:
 for policy in plan['matrix']['policies']:
  for block in plan['matrix']['blocks']:
   ys={};trace=work/'trace.json'
   for key,mode,factor in [('adaptive1x','adaptive',0),('adaptive8x','adaptive',3),('fixed8x','fixed',3)]:
    cmd=[str(host),f'/private/tmp/fatstack-r4-001/{policy}/{mode}.dylib','8000',str(block),str(factor),'1',str(len(x)),str(trace),'0'];ys[key]=render_float32(cmd,x)
   for a,b in [('adaptive1x','adaptive8x'),('fixed8x','adaptive8x')]:
    for lo,hi in plan['windows']:
     q=ys[a][lo:hi];z=ys[b][lo:hi];d=z.astype(float)-q.astype(float);rows.append(dict(policy=policy,block=block,a=a,b=b,start=lo,end=hi,unequal_words=int(np.count_nonzero(q.view('u4')!=z.view('u4'))),rms=float(rms(d)),peak=float(np.max(np.abs(d)))))
write_json(H/'tail-localization.json',{'plan_sha256':sha256(H/'TAIL-PLAN.json'),'renders':12,'records':rows,'output_audio_retained':False})
print(json.dumps([r for r in rows if r['start']>=11592],indent=2))
