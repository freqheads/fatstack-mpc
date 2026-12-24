from pathlib import Path
import json,shutil,subprocess,re,sys
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;C=HERE.parents[1];OUT=Path('/private/tmp/fatstack-r2-096');OUT.mkdir(exist_ok=True)
BASE=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
SH=OUT/'dsp-lab';shutil.copytree(BASE/'src/dsp_lab/include',SH/'src/dsp_lab/include',dirs_exist_ok=True)
logs=[];hashes={};commands=[]
def execute(cmd,cwd=None):
 commands.append(cmd);p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True);row={'command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};logs.append(row);return p
# Select one additive baseline per header. No rejected hunk is accepted as integration.
patches=['agents/023/dsp-lab.patch','agents/038/dsp-lab.patch','agents/043/dsp-lab.patch','agents/041/dsp-lab.patch','coordinator/tanh-plateau-policy-dsp-lab.patch','coordinator/uniform-clip-dsp-lab.patch']
selected=[]
for n,p in enumerate(patches):
 source=C/p;hashes[str(source)]=sha256(source)
 chunks=re.split(r'(?=^--- )',source.read_text(),flags=re.M)
 keep=[]
 for chunk in chunks:
  if not chunk.startswith('--- '):continue
  target=re.search(r'^\+\+\+ b/(.+)$',chunk,re.M)
  if target and target[1].startswith('src/dsp_lab/include/'):
   keep.append(chunk);selected.append({'patch':p,'file':target[1]})
 dest=OUT/f'{n:02d}.patch';dest.write_text(''.join(keep))
 result=execute(['patch','--batch','-p1','--forward','-i',str(dest)],SH)
 if result.returncode:raise RuntimeError('Fresh selected patch failed: '+p)
shutil.copytree('/private/tmp/fatstack-r2-uniform-clip/src',OUT/'src',dirs_exist_ok=True)
report=json.loads((C/'coordinator/results/uniform-clip-quality.json').read_text())
for original in report['commands'][:2]:
 cmd=[]
 for v in original:
  if v.startswith('-I') and ('/dsp-lab/' in v or '/site-packages/dsp_lab/' in v):continue
  v=v.replace('/private/tmp/fatstack-r2-uniform-clip/',str(OUT)+'/')
  cmd.append(v)
 cmd.insert(1,'-I'+str(SH/'src/dsp_lab/include'))
 if any(v.endswith('/sdk-test.cpp') for v in cmd):
  source=Path('/private/tmp/fatstack-r2-uniform-clip/sdk-test.cpp');(OUT/'sdk-test.cpp').write_text(source.read_text().replace('/private/tmp/fatstack-r2-uniform-clip/',str(OUT)+'/'))
 p=execute(cmd)
 if p.returncode:break
 if '-dynamiclib' not in cmd:execute([str(OUT/'test')])
# Dependency closure: reject any DSP Lab header outside curated private include tree.
compilecmd=commands[-2] if commands[-1]==[str(OUT/'test')] else commands[-1]
wrapper=commands[len(patches)]
dep=wrapper[:];oi=dep.index('-o');dep=dep[:oi]+['-M'];dep=[v for v in dep if not v.endswith('.o') and v not in ('-shared','-dynamiclib')]
r=execute(dep)
deps=re.findall(r'\S*dsp_lab/\S+\.hpp',r.stdout)
outside=[v for v in deps if not v.startswith(str(SH))]
for p in list((SH/'src/dsp_lab/include').rglob('*.hpp'))+list((OUT/'src').glob('*'))+[OUT/'auto.dylib',OUT/'test',Path(__file__)]:
 if p.is_file():hashes[str(p)]=sha256(p)
result={'worker_id':'096','question':'Reconstruct selected shared component proposals and verify current uniform consumer/API closure','kind':'replication','status':'passed_bounded_reconstruction' if all(x['exit']==0 for x in logs) and not outside else 'failed','method':'Fresh baseline shared include tree plus curated retained header patches, current complete wrapper copied with hashes, one private include root; native rebuild and actual SDK contract execution, no timings.','commands':commands,'reconstruction':selected,'checks':logs,'hashes':hashes,'scalar_results':{'patch_failures':sum(x['exit']!=0 for x in logs[:len(patches)]),'commands_failed':sum(x['exit']!=0 for x in logs),'dependency_headers':len(set(deps)),'outside_private_shared_headers':outside},'conclusion':'Selected uniform consumer closure is separately reconstructed; no concatenated rejected patches treated as success. 001/023 and037/043 baseline duplicates avoided by selecting023 and043. 056/065 reset/prime-history proposals are intentionally not selected by current uniform consumer; unresolved combined integration remains a gap.','limits':['Fresh shared header reconstruction only: wrapper uses current private staged source, not all historical wrapper patches.','No fresh audio render, CPU timing, actual MPC, listening or portable compiler claim.','No wheel/sdist/public pin/full shared-suite qualification; API documentation remains distributed across retained patch records.','Existing CMSIS object dependencies reused and hashed separately below; no SDK mutation.'],'runnable_candidate_path':str(OUT/'auto.dylib'),'input_hashes':{'sdk_test':sha256(OUT/'sdk-test.cpp')},'scope':'native Apple ARM64 full-wrapper build and actual SDK lifecycle/state/ceiling checks; selected API closure, not full quality acceptance'}
for v in wrapper:
 if v.endswith('.o'):result['hashes'][v]=sha256(v)
write_json(HERE/'result.json',result)
print(json.dumps({'status':result['status'],'scalar_results':result['scalar_results'],'test':logs[-2].get('stdout','')[:400]}))
