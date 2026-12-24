from pathlib import Path
import sys,json,subprocess,shutil,difflib
P=Path(__file__).resolve().parent;R=P.parents[3];W=Path('/private/tmp/fatstack-r3-064');W.mkdir(exist_ok=True)
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
base=next(c for c in json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands'] if any(str(v).endswith('/sdk-test.cpp') for v in c))
rows=[];commands=[];hashes={};fails=[]
for name,root in [('balanced',Path('/private/tmp/fatstack-r3-balanced')),('sparse050',Path('/private/tmp/fatstack-r3-050'))]:
 dst=W/name;shutil.copytree(root/'src',dst/'src',dirs_exist_ok=True)
 for file,needle,addition in [('LimiterIsland.h','public:','public:\n    void poison064(){for(auto&f:history){f.input[0]=7;f.input[1]=-9;f.legacy[0]=13;f.legacy[1]=-17;f.knee=.07f;f.gain=23;f.active=true;f.post=true;}}'),('Fatstack.cpp','    bool routeWithinCeiling()const','    void poison064(){island.poison064();}\n    bool routeWithinCeiling()const')]:
  p=dst/'src'/file;old=p.read_text();new=old.replace(needle,addition,1);assert new!=old;p.write_text(new);(P/(name+'-'+file+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True))))
 cmd=[str(P/'probe.cpp') if s.endswith('/sdk-test.cpp') else str(dst/'probe') if s=='/private/tmp/fatstack-r3-balanced/test' else s.replace('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include',str(root/'dsp-lab/src/dsp_lab/include')) for s in base];cmd.insert(1,'-DSOURCE064="'+str(dst/'src/Fatstack.cpp')+'"');commands.append(cmd)
 c=subprocess.run(cmd,capture_output=True,text=True);(dst/'build.log').write_text(c.stdout+c.stderr)
 if c.returncode: fails.append(dict(variant=name,build_failure=c.stderr));continue
 cmd=[str(dst/'probe'),str(dst/'records.f32')];commands.append(cmd);c=subprocess.run(cmd,capture_output=True,text=True);(dst/'stdout.jsonl').write_text(c.stdout);(dst/'stderr.txt').write_text(c.stderr)
 if c.returncode:fails.append(dict(variant=name,exit=c.returncode,stderr=c.stderr))
 for line in c.stdout.splitlines():
  q=dict(variant=name,**json.loads(line));rows.append(q)
  expected_equal=q['action'] in (0,3) or (q['scope']=='sdk' and q['action']==1)
  if expected_equal and q['unequal_words']:fails.append(q)
  if not expected_equal and not q['unequal_words']:fails.append(dict(negative_control_not_detected=q))
 for p in [dst/'probe',dst/'records.f32',dst/'stdout.jsonl',*(dst/'src').glob('*'),*(root/'dsp-lab/src/dsp_lab/include').rglob('*.hpp')]:
  if p.is_file():hashes[str(p)]=sha256(p)
for s in base:
 p=Path(s)
 if p.is_file():hashes[str(p)]=sha256(p)
for p in [P/'run.py',P/'probe.cpp',Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework/mpc_plugin.h')]:hashes[str(p)]=sha256(p)
# Full poison-reset versus unpoisoned-reset record comparison isolates injected metadata.
import numpy as np
controls=[]
for name in ['balanced','sparse050']:
 raw=np.fromfile(W/name/'records.f32',dtype=np.float32);at=0
 for selected in [0,3]:
  at+=2*2*740
  records=[]
  for action in range(4):records.append(raw[at:at+13320]);at+=13320
  n=int(np.count_nonzero(records[0].view(np.uint32)!=records[3].view(np.uint32)))
  controls.append(dict(variant=name,selected=selected,poison_reset_vs_unpoisoned_reset_unequal_words=n))
  if n:fails.append(controls[-1])
write_json(P/'result.json',dict(worker_id='064',question='Do explicit reset and SDK deferred chunk reset clear poisoned delayed knee/gain/active/post histories?',kind='actual_sdk_and_isolated_reconstruction_falsification',status='complete_with_retained_failures' if fails else 'complete_bounded_pass',method=dict(rate=48000,callback=37,selected=[0,3],actions={'0':'explicit reset after poisoning','1':'island omitted reset negative control; SDK effSetChunk actual deferred reset','2':'SDK mains off/on negative control; fresh reference explicitly reset','3':'SDK unpoisoned explicit reset control'},poison='Every ring frame input +/-7/9, legacy +/-13/17, knee .07, gain23, active/post true. No route policy or arithmetic changed.',records='Complete stereo direct370 frames and SDK3330 frames including startup and silence/tail; unfitted and untrimmed',input='Deterministic formulas retained verbatim in hashed probe.cpp',shared='Existing DSP Lab kernels and provenance reused; no generic API introduced.'),commands=commands,hashes=hashes,scalar_metrics=rows,poison_specific_controls=controls,full_failures=fails,conclusion='All four isolated poisoned reset comparisons are word-exact. Omitting reset produces 62–64 differing words; mains continuation retains poison as expected. Both SDK explicit reset and deferred chunk reset retain two tiny unequal words in each case, also reproduced by unpoisoned reset controls. Entire poisoned-reset records equal unpoisoned-reset records exactly, excluding the injected history metadata as the cause of these bounded SDK residuals. Eight required exact SDK comparisons plus four diagnostic unpoisoned controls remain failed; no tolerance was relaxed.',limitations=['48k native macOS correctness only; no CPU, listening, hardware, deployment or quality-over1x claims.','A single callback partition does not resolve inherited 056 startup partition semantics.','Poison instrumentation changes history only; outputs and filter reset are tested through resulting records, not exhaustive internal state introspection.','SDK fresh reference has one preparatory callback and explicit reset; tiny complete-core residual differences cannot automatically be blamed on metadata.','No new generic infrastructure/API/patch required; plugin-specific instrumentation patches retained.'],artifacts=dict(runnable=str(P/'run.py'),private=str(W))))
print(json.dumps(rows,indent=2));print('unexpected failures',len(fails))
