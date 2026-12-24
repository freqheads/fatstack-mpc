"""Fatstack-specific exact default/off/shadow comparisons using shared probes."""
import argparse,json,subprocess
from pathlib import Path
import sys
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import write_json,sha256
p=argparse.ArgumentParser(__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--released',type=Path,required=True);a=p.parse_args()
here=Path(__file__).resolve().parent;build=json.loads((a.capture/'build.json').read_text())
cmd=build['variants']['legacy']['command'].copy();cmd[cmd.index('-shared'):cmd.index('-shared')+2]=[]
cmd[cmd.index(str(here.parents[1]/'mpc-skin/plugins/Fatstack/src/Fatstack.cpp'))]=str(here/'contracts.cpp')
# A host links no CMSIS C objects; libraries own their kernels.
cmd=[v for v in cmd if not v.endswith('.o')];cmd[-1]=str(a.capture/'contracts')
subprocess.run(cmd,check=True,capture_output=True)
rows=[]
for cohort,reference,candidate,modes,dynamic in [
 ('default_vs_release',a.released,a.capture/'legacy.dylib',range(4),1),
 ('off_vs_release',a.released,a.capture/'island.dylib',[0],0),
 ('replay_vs_shadow',a.capture/'shadow.dylib',a.capture/'island.dylib',range(4),1),
 ('auto_replay_vs_shadow',a.capture/'auto-shadow.dylib',a.capture/'auto.dylib',range(4),1)]:
 for rate in (44100,48000,96000,192000):
  t=signals.time_axis(rate,16384)
  raw=signals.tone(t,1319.37,.35)+signals.normal_noise(.11,len(t),seed=rate)
  raw[3000:4200]=0;x=signals.stereo(raw,-raw*.53)
  x[3199,0]=np.nan;x[5907,1]=np.inf;x[8400,0]=-np.inf
  for block in (1,37,128,511):
   for mode in modes:
    command=[str(a.capture/'contracts'),str(reference),str(candidate),str(rate),str(block),str(mode),str(dynamic),str(len(x))]
    result=subprocess.run(command,input=x.astype('<f4').tobytes(),capture_output=True)
    if result.returncode==2:raise RuntimeError(result.stderr.decode())
    row={'cohort':cohort,**json.loads(result.stdout),'source_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest()};rows.append(row)
    write_json(a.capture/'contracts.json',{'status':'running','host_command':cmd,'cases':rows})
    print(cohort,rate,block,mode,row['unequal'],flush=True)
write_json(a.capture/'contracts.json',{'status':'complete','host_command':cmd,'host_sha256':sha256(a.capture/'contracts'),'cases':rows,'passed':all(r['finite'] and r['unequal']==0 for r in rows)})
print('PASS' if all(r['unequal']==0 for r in rows) else 'FAIL',len(rows),'cases',sum(r['words'] for r in rows),'words')
raise SystemExit(0 if all(r['finite'] and r['unequal']==0 for r in rows) else 1)
