from pathlib import Path
import json,difflib,sys
import numpy as np
P=Path(__file__).resolve().parent;W=Path('/private/tmp/fatstack-r3-056')
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
r=json.loads((P/'result.json').read_text());stage=[]
for profile in [0,1]:
 for s in range(3):
  paths=[W/f'balanced--1-{profile}-0-{part}.f32.stage{s}' for part in [1,37]]
  a,b=[np.fromfile(p,dtype='f8').reshape(-1,3) for p in paths];bad=np.argwhere(a.view('u8')!=b.view('u8'))
  stage.append(dict(profile=profile,stage=s,first_mismatch=bad[0].tolist() if len(bad) else None,scalar_first_frame=a[0].tolist(),block_first_frame=b[0].tolist(),unequal_words=len(bad),hashes={str(p):sha256(p) for p in paths}))
r['stage_localization']=stage
r['conclusion']='Original 054 witnesses reproduced byte-identically. The first divergent layer is the second HP stage at frame zero, before limiter observer/island/delay: chunk-wide IdleGate lookahead wakes the 37-frame callback while scalar callback remains asleep. The 44.1k constructor HP coefficient ramp attenuates HP0 output below threshold at frame zero. HP0 outputs match, HP1 activity and ramp clocks diverge. Prepared-instance no-op rate notification replaces startup ramps with final HP coefficients and removes both observed partition failures; mains cycles alone retain them. Released dylib, released source and guarded-default fixed1x also exhibit dense peak1.977104187 and match each other exactly. Therefore failure is inherited core activity/ramp partition semantics, exposed downstream by the island, rather than uniquely adaptive state. No behavior-changing fix is proposed because preserving released lineage and making partitions invariant conflict for this witness.'
r['summary']={'records':len(r['scalar_metrics']),'failed_partition_comparisons':sum(x.get('unequal_words',0)>0 for x in r['scalar_metrics']),'original054_raw_records_reproduced':4,'first_divergent_core_stage':1,'first_divergent_frame':0,'rate_notification_controls_partition_failures':sum(x.get('unequal_words',0)>0 for x in r['scalar_metrics'] if x.get('lifecycle') in [1,3]),'reusable_api_added':False,'fix_proposed':False}
r['limitations']+=['Rate notification and roundtrip change startup response; they are diagnostic controls, not approved fixes or transparent lifecycle equivalence.','Only callback1/37 compared here; 054 retains the original other-partition and 48k evidence.','Release binary and source paths are separately measured. No full environment/system-header provenance closure.','Stage hooks record existing arithmetic and activity decisions only; no new generic kernel or DSP Lab API added.']
for root in [Path('/private/tmp/fatstack-1.3.0/Fatstack/src'),W/'src']:
 for p in root.glob('*'):
  if p.is_file():r['hashes'][str(p)]=sha256(p)
for p in [P/'analyze.py',Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')]:r['hashes'][str(p)]=sha256(p)
a=Path('/private/tmp/fatstack-r3-balanced/src/FatstackCore.h');b=W/'src/FatstackCore.h';patch=''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),fromfile='a/FatstackCore.h',tofile='b/FatstackCore.h'));(P/'instrumentation.patch').write_text(patch);r['hashes'][str(P/'instrumentation.patch')]=sha256(P/'instrumentation.patch');write_json(P/'result.json',r)
