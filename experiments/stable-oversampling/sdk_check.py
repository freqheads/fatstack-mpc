import argparse,sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import write_json,sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'adaptive-oversampling'))
import run_study as old
p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--sdk-plugin',type=Path,required=True);a=p.parse_args();rows=[]
for rate in (44100,48000,96000,192000):
 for block in (37,511):
  for name in ('bass_sine','wide_noise','transient_train'):
   x=old.fixture(name,rate,1.5,holdout=True);outputs=[]
   for plugin in (a.capture/'auto.dylib',a.sdk_plugin):
    args=SimpleNamespace(output=a.capture,plugin=plugin);y,trace=old.render(args,x,rate,block,[40,25,-3],'8x',True);outputs.append(y)
   unequal=int(np.count_nonzero(outputs[0].view(np.uint32)!=outputs[1].view(np.uint32)))
   rows.append({'rate':rate,'block':block,'probe':name,'words':int(x.size),'unequal':unequal,'metrics':old.score(*outputs,rate)})
write_json(a.capture/'sdk-native-check.json',{'cases':rows,'reference_sha256':sha256(a.capture/'auto.dylib'),'sdk_binary_sha256':sha256(a.sdk_plugin),'bit_exact':all(r['unequal']==0 for r in rows)})
print('SDK/native',len(rows),'cases',sum(r['unequal'] for r in rows),'unequal')
raise SystemExit(0 if all(r['unequal']==0 for r in rows) else 1)
