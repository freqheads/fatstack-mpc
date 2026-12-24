"""Plugin-specific bounded compiler dependency audit; no DSP execution or timing."""
import json, re, shlex, shutil, subprocess
from collections import Counter
from pathlib import Path
from dsp_lab.provenance import sha256, write_json
HERE=Path(__file__).resolve().parent
STUDY=HERE.parents[1]
TMP=Path('/private/tmp/fatstack-r3-094'); TMP.mkdir(exist_ok=True)
RES=json.loads((STUDY/'resources.json').read_text())
NAMES=['guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous','post_balanced','post_contiguous']
hashes={}; commands=[]; rows=[]; negatives=[]; failures=[]
def digest(p):
 p=Path(p); v=sha256(p); hashes[str(p)]=v; return v
def run(cmd):
 p=subprocess.run(cmd,text=True,capture_output=True,timeout=45)
 commands.append({'command':cmd,'returncode':p.returncode,'stderr':p.stderr,'stdout':p.stdout})
 return p
def role(p):
 if 'dsp_lab/include' in p:return 'DSP Lab headers'
 if 'CMSIS-DSP/' in p:return 'CMSIS headers'
 if 'mpc-plugin-builder-sdk/framework' in p:return 'MPC SDK headers'
 if '/src/' in p and '/fatstack-r' in p:return 'plugin sources and headers'
 return 'compiler SDK or standard library headers'
def strip(cmd):
 out=[]; skip=False
 for v in cmd:
  if skip:skip=False;continue
  if v=='-o':skip=True;continue
  if v in ['-shared','-dynamiclib'] or v.endswith('.o'):continue
  out.append(v)
 return out
for name in NAMES:
 c=RES['round3_candidates'][name]; report=STUDY/c['report']; d=json.loads(report.read_text());digest(report)
 for mode in ['default','fixed','adaptive']:
  binary=c[mode]; cmd=next(x for x in d['commands'] if isinstance(x,list) and '-dynamiclib' in x and binary in x)
  src=next(x for x in cmd if x.endswith('/src/Fatstack.cpp'))
  dep=TMP/(name+'-'+mode+'.d'); p=run(strip(cmd)+['-M','-H','-MF',str(dep),'-MT','candidate'])
  if p.returncode:failures.append({'candidate':name,'mode':mode,'error':'dependency scan failed'});continue
  deps=shlex.split(dep.read_text().split(':',1)[1].replace('\\\n',' '))
  ds={x:digest(x) for x in deps}; counts=Counter(role(x) for x in deps)
  stack=[src];edges=[]
  for line in p.stderr.splitlines():
   m=re.match(r'^(\.+) (/.+)$',line)
   if m:
    depth=len(m[1]); path=m[2]; stack=stack[:depth]
    if len(stack)==depth:edges.append({'from':stack[-1],'to':path});stack.append(path)
  objects={x:digest(x) for x in cmd if x.endswith('.o')}
  bh=digest(binary)
  rr=d.get('hashes',{})
  receipt=rr.get('source');matches=[str(q) for q in Path(src).parent.iterdir() if q.is_file() and digest(q)==receipt] if receipt else []
  rows.append({'candidate':name,'mode':mode,'report':str(report),'binary':binary,'binary_sha256':bh,'translation_unit':src,'translation_unit_sha256':ds[src], 'recorded_hashes_source':receipt,'recorded_hashes_source_matching_paths':matches,'dependencies':ds,'dependency_roles':dict(counts),'include_edges':edges,'link_object_hashes':objects,'historical_execution_binding':'not established by this fresh dependency scan; consult existing execution records'})
  if mode=='adaptive':
   for filename in ['Fatstack.cpp','LimiterIsland.h']:
    stage=TMP/(name+'-'+filename.replace('.','-')); shutil.copytree(Path(src).parent,stage,dirs_exist_ok=True)
    target=stage/filename; before=sha256(target);target.write_text('#error WORKER094_MUTATION_DETECTED\n'+target.read_text())
    ncmd=[str(stage/'Fatstack.cpp') if x==src else x for x in strip(cmd)]
    pp=run(ncmd+['-E','-o','/dev/null'])
    ok=pp.returncode!=0 and 'WORKER094_MUTATION_DETECTED' in pp.stderr and before!=sha256(target)
    negatives.append({'candidate':name,'mutated_source':filename,'private_path':str(target),'before_sha256':before,'after_sha256':digest(target),'compiler_rejected':ok,'historical_binary_changed':sha256(binary)!=bh,'original_hashes_source_would_detect':bool(receipt and before==receipt),'dependency_snapshot_would_detect':str(Path(src).parent/filename) in ds})
    if not ok:failures.append({'candidate':name,'mutation_not_detected':filename})
# Existing CMSIS receipt checks cover source/object roles, not retroactive recompilation.
cmsis=[]
for b in [Path(RES['cmsis_objects']),Path('/private/tmp/fatstack-r2-023/objects/build.json')]:
 d=json.loads(b.read_text()); digest(b)
 checks=[]
 for rel,h in d.get('source_files_sha256',{}).items():
  roots=[Path(v).parents[2] for x in d['commands'] for v in x['argv'] if v.endswith('.c')]
  path=roots[0]/rel
  checks.append({'path':str(path),'recorded':h,'current':digest(path) if path.exists() else None,'match':path.exists() and sha256(path)==h})
 object_checks=[{'path':x['path'],'recorded':x['sha256'],'current':digest(x['path']),'match':sha256(x['path'])==x['sha256']} for x in d['objects']]
 cmsis.append({'object_receipt_checks':object_checks,'receipt':str(b),'keys':list(d),'source_receipt_checks':checks,'raw_record':d})
post=STUDY/'coordinator/results/post-builds.json'
post_note={'report':str(post),'sha256':digest(post),'scope':'Coordinator records 64 exact native installed-wheel cases and four strict ARM32/64 links. Not independently rerun; not target execution or historical original-binary closure.'} if post.exists() else None
write_json(HERE/'dependencies.json',rows);write_json(HERE/'negative-controls.json',negatives);write_json(HERE/'cmsis.json',cmsis);write_json(HERE/'commands.json',commands)
digest(__file__);digest(STUDY/'resources.json');write_json(HERE/'hashes.json',hashes)
result={'worker_id':'094','question':'Do final eight candidate provenance records identify actual translation units, active dependencies, CMSIS objects and mutation gaps?','kind':'fresh compiler dependency graph and private negative mutation audit','status':'complete_with_historical_closure_gaps' if not failures else 'audit_failed','method':'Run recorded native compiler preprocessing flags with -M -H for all three modes; retain active include graph, current source/header/binary/object hashes. Inject #error into private copied translation unit and active LimiterIsland header for each adaptive candidate. Compare CMSIS source receipts without rebuilding or executing DSP.','commands':'commands.json','source_binary_input_shared_dependency_hashes':'hashes.json','input_hashes':{},'scalar_metrics':{'candidates':len(NAMES),'compiler_dependency_scans':len(rows),'dependency_paths':len(set(p for r in rows for p in r['dependencies'])),'negative_mutations':len(negatives),'detected_mutations':sum(n['compiler_rejected'] for n in negatives),'source_receipt_misidentifies_translation_unit_scans':sum(bool(r['recorded_hashes_source_matching_paths']) and r['translation_unit'] not in r['recorded_hashes_source_matching_paths'] for r in rows),'cmsis_object_receipt_mismatches':sum(not c['match'] for r in cmsis for c in r['object_receipt_checks']),'cmsis_source_receipt_mismatches':sum(not c['match'] for r in cmsis for c in r['source_receipt_checks'])},'supplemental_package_target_record':post_note,'full_failures':failures,'conclusion':'Fresh active dependency closure and negative controls are recorded. A hashes.source field can name LimiterIsland.h and does not bind Fatstack.cpp, other headers or object dependencies. Fresh hashes are not proof that historical executed binaries came from these exact inputs.','limitations':['Native dependency scans only; no binary rebuilding, DSP execution, timings, hardware or listening.','Current SDK, compiler resource and standard library headers are hashed where actually included, but historical versions at original compilation are not established.','CMSIS source receipts and present object hashes do not establish every original C translation-unit system-header dependency or source-to-object reproducibility.','Linker executable, dylib runtime dependencies, implicit startup/runtime objects, OS libraries and historical compiler environment are not fully closed.','Package and ARM target closure are owned by 083 and 086; these native graphs do not transfer to installed wheel or ARM build.','No source lock is claimed; 097 must freeze later identities before holdout/timing.','No input audio used.'], 'artifact':str(HERE/'dependencies.json')}
write_json(HERE/'result.json',result)
print(json.dumps(result['scalar_metrics']))
