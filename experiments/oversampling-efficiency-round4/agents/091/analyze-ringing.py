from pathlib import Path
import json,hashlib
import numpy as np
from dsp_lab.hosts import render_float32
A=Path(__file__).resolve().parent;S=Path('/private/tmp/fatstack-r4-091');x=np.zeros((2049,2),np.float32);x[256]=[.6,-.43];x[1024]=[-.51,.67];x[1600]=[.37,-.59]
plan={'purpose':'Supplemental ringing localization; primary complete outputs unchanged','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'binary_hashes':{str(S/(v+'-off')):hashlib.sha256((S/(v+'-off')).read_bytes()).hexdigest()for v in ['baseline','wrong']},'factor':[2,4,8],'block':128,'post':False,'active':False,'window':'All frames except exact delayed impulse centers288/1056/1632; includes every other startup/reset/tail frame; diagnostic only'}
(A/'ringing-PLAN.json').write_text(json.dumps(plan,indent=2)+'\n');rows=[]
for f in [1,2,3]:
 cmd0=[str(S/'baseline-off'),'128',str(f),'0'];cmd1=[str(S/'wrong-off'),'128',str(f),'0'];a=render_float32(cmd0,x);b=render_float32(cmd1,x);mask=np.ones(2049,bool);mask[[288,1056,1632]]=False;d=b.astype(float)-a.astype(float);dm=d.copy();dm[~mask]=0;i=np.unravel_index(abs(dm).argmax(),dm.shape)
 rows.append({'factor':2**f,'commands':[cmd0,cmd1],'noncenter_unequal_words':int(np.count_nonzero(a[mask].view(np.uint32)!=b[mask].view(np.uint32))),'noncenter_peak':float(np.max(abs(d[mask]))),'witness':{'frame':int(i[0]),'channel':int(i[1]),'correct':float(a[i]),'wrong':float(b[i])}})
(A/'ringing-result.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
