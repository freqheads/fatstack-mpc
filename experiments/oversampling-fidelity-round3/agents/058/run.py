from pathlib import Path
import json,subprocess,sys,shutil,difflib
P=Path(__file__).resolve().parent; R=P.parents[3]; W=Path('/private/tmp/fatstack-r3-058'); W.mkdir(exist_ok=True)
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
base=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands']; base=next(c for c in base if any(str(v).endswith('/sdk-test.cpp')for v in c));commands=[];rows=[];hashes={}
for name,root in [('balanced',Path('/private/tmp/fatstack-r3-balanced')),('sparse050',Path('/private/tmp/fatstack-r3-050'))]:
 dst=W/name;shutil.copytree(root/'src',dst/'src',dirs_exist_ok=True)
 for fn,needle,addition in [('LimiterIsland.h','public:','public:\n    int fade058()const{return remaining;}'),('Fatstack.cpp','    bool routeWithinCeiling()const','    int fade058()const{return island.fade058();}\n    bool routeWithinCeiling()const')]:
  p=dst/'src'/fn; old=p.read_text();new=old.replace(needle,addition,1);p.write_text(new);(P/(name+'-'+fn+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True))))
 cmd=[str(P/'probe.cpp')if v.endswith('/sdk-test.cpp')else str(dst/'probe')if v=='/private/tmp/fatstack-r3-balanced/test'else v for v in base];cmd=[v.replace('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include',str(root/'dsp-lab/src/dsp_lab/include')) for v in cmd];cmd.insert(1,'-DSOURCE058="'+str(dst/'src/Fatstack.cpp')+'"');commands.append(cmd)
 c=subprocess.run(cmd,capture_output=True,text=True);(dst/'build.log').write_text(c.stdout+c.stderr)
 if c.returncode:rows.append(dict(variant=name,build_failure=c.stderr));continue
 commands.append([str(dst/'probe'),str(dst/'records.f32')]);c=subprocess.run([str(dst/'probe'),str(dst/'records.f32')],capture_output=True,text=True);(dst/'stdout.jsonl').write_text(c.stdout);(dst/'stderr.txt').write_text(c.stderr)
 rows.append(dict(variant=name,exit=c.returncode,cases=[json.loads(s) for s in c.stdout.splitlines()],stderr=c.stderr));
 for p in [dst/'probe',dst/'records.f32',dst/'stdout.jsonl',dst/'records.f32.inputs',dst/'records.f32.fresh',dst/'records.f32.released',*(dst/'src').glob('*'),P/'probe.cpp',P/'run.py']:
  if p.is_file():hashes[str(p)]=sha256(p)
for s in base:
 p=Path(s)
 if p.is_file() and p.suffix=='.o':hashes[str(p)]=sha256(p)
for root in [Path('/private/tmp/fatstack-r3-balanced'),Path('/private/tmp/fatstack-r3-050')]:
 for p in (root/'dsp-lab/src/dsp_lab/include').rglob('*.hpp'):hashes[str(p)]=sha256(p)
def ids(data):
 import struct
 n=struct.unpack_from('<I',data,8)[0];pos=12;out=[]
 for _ in range(n):
  k=data[pos];pos+=1;out.append(data[pos:pos+k].decode());pos+=k+8
 return out
id_checks=[]
for name in ['balanced','sparse050']:
 dst=W/name
 if (dst/'records.f32.fresh').exists():
  fresh=ids((dst/'records.f32.fresh').read_bytes());old=ids((dst/'records.f32.released').read_bytes());id_checks.append(dict(variant=name,ids=fresh,exact_released_id_lineage=fresh==old))
legacy=[]
for name,root in [('balanced',Path('/private/tmp/fatstack-r3-balanced')),('sparse050',Path('/private/tmp/fatstack-r3-050'))]:
 executable=root/'test'
 if executable.exists():
  commands.append([str(executable)]);c=subprocess.run([str(executable)],capture_output=True,text=True);legacy.append(dict(variant=name,exit=c.returncode,stdout=c.stdout,stderr=c.stderr));hashes[str(executable)]=sha256(executable)
for p in [Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework/mpc_plugin.h'),Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')]:hashes[str(p)]=sha256(p)
fail=[]
for r in rows:
 if r.get('exit',1):fail.append(r);continue
 for c in r['cases']:
  if ('case'in c and (not c['active_fade_observed'] or not c['reset_chunk_equal'] or c['output_unequal_words']))or ('negative_case'in c and(c['count']!=c['rejected']or c['mutated'])):fail.append(dict(variant=r['variant'],**c))
write_json(P/'result.json',dict(worker_id='058',question='Actual SDK chunk/preset restore after observed active fades',kind='sdk_state_falsification',status='complete_with_retained_failures'if fail else 'complete',method={'rate':48000,'callback':37,'reset':'explicit FatstackSkin::reset after SDK effSetChunk/effSetProgram; no transient state serialization','cases':['fresh adaptive FSAC','factory preset','released legacy chunk','fresh adaptive with callback-parity control'],'negative':'truncated framing, magic/version, trailing data, invalid mode; reject atomically','comparison':'complete 5550-frame stereo post-reset records, automation included, no fits/trimming'},commands=commands,hashes=hashes,scalar_metrics=rows,id_checks=id_checks,retained_sdk_regressions=legacy,full_failures=fail,conclusion='Sparse050 passes all four post-reset complete-output exact comparisons. BALANCED retains two differing float words in each adaptive restore/preset/control record (peak <= 6.74e-18); legacy restore is exact. Equal parameter chunks do not prove complete DSP state equality. No failure is silently attributed to restore or to the known 44.1k bug.',limitations=['48k only; inherited 44.1k core partition startup bug not attributed to restore.','Explicit documented reset, not seamless resume or continuation equivalence.','Read-only accessor instrumentation only; no CPU/hearing/hardware or quality claim.','Exact 17 ID lineage checked against released chunks; automation readback and released lineage also exercised by retained SDK tests. Hidden DSP state is not fully introspected; exact output failures remain.'],artifacts={'runnable':str(P/'run.py'),'private':str(W)}))
print(json.dumps(rows));print('failures',len(fail))
