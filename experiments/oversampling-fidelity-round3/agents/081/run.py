from pathlib import Path
import shutil,subprocess,json,os,re
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; C=A.parents[1]; O=Path('/private/tmp/fatstack-r3-081/attempt3'); BASE=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab')
assert not O.exists();O.mkdir();T=O/'dsp-lab'
shutil.copytree(BASE,T,ignore=shutil.ignore_patterns('.git','__pycache__','build','dist','*.egg-info'))
R={'worker_id':'081','question':'Do only retained patches reconstruct final BALANCED+contiguous shared headers without sibling includes?','kind':'patch_only_reconstruction_and_executable_include_audit','status':'running','method':'Fresh public DSP Lab source copy; sequential patch utility, no sibling source fallback. Compare final hashes read-only; standalone executable includes and retained contracts.','commands':[],'patches':[],'checks':[],'full_failures':[],'limitations':['Bounded native include/contracts audit, no CPU, fidelity, hardware or listening claim.','No wheel/package or full plugin rebuild; coordinator package evidence is separate.','Read-only final private headers used for hash comparison only; never copied.']}
def run(cmd,cwd=None):
 p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True);r={'command':cmd,'cwd':str(cwd or Path.cwd()),'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};R['commands'].append(cmd);R['checks'].append(r)
 if p.returncode:R['full_failures'].append(r)
 return r
patches=[C/'agents/001/dsp-lab.patch',C/'coordinator/vector-hermite-dsp-lab.patch',C/'agents/022/dsp-lab.patch',C/'agents/044/dsp-lab.patch',A/'050-shared-only.patch',C/'coordinator/sparse-contiguous-dsp-lab.patch']
for p in patches:
 R['patches'].append({'path':str(p),'sha256':sha256(p)});run(['patch','--batch','-p1','-i',str(p)],T)
H=T/'src/dsp_lab/include/dsp_lab'
R['header_hashes']={p.name:sha256(p) for p in sorted(H.glob('*.hpp'))}
R['comparisons']={}
for name in ['guardband','045','balanced','050','contiguous','balanced-contiguous']:
 stage=Path('/private/tmp/fatstack-r3-'+name);src=stage/'src/LimiterIsland.h'
 if not src.exists():continue
 roots=re.findall(r'#include [<"]dsp_lab/([^>"]+)',src.read_text());closure=set();missing=[]
 def visit(n):
  if n in closure:return
  closure.add(n);p=H/n
  if not p.exists():missing.append(n);return
  for child in re.findall(r'#include [<"](?:dsp_lab/)?(runtime[^>"]+)',p.read_text()):visit(child)
 for n in roots:visit(n)
 target=stage/'dsp-lab/src/dsp_lab/include/dsp_lab'
 R['comparisons'][name]={'roots':roots,'closure':sorted(closure),'missing':missing,'hash_matches':{n:(sha256(H/n)==sha256(target/n)) for n in sorted(closure) if (H/n).exists() and (target/n).exists()}}
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(H.parent),'-DARM_MATH_NEON','-DDISABLEFLOAT16']+['-I/private/tmp/fatstack-r2-cmsis/'+x for x in ['Include','PrivateInclude','ComputeLibrary/Include']]
selected=R['comparisons']['balanced-contiguous']['closure']
R['standalone']={}
for n in selected:
 s=O/(n+'.cpp');s.write_text('#include <dsp_lab/'+n+'>\nint main(){return 0;}\n');b=O/(n+'.exe');c=run(flags+[str(s),'-o',str(b)]);R['standalone'][n]={'compile_exit':c['exit']}
 if not c['exit']:R['standalone'][n]['execute_exit']=run([str(b)])['exit']
R['contracts']={}
for name in ['sparse_contiguous_test.cpp','monotonic_window.cpp','hermite.cpp','scalar_state_copy.cpp']:
 s=T/'tests/cpp'/name;b=O/(name+'.exe')
 if not s.exists():R['contracts'][name]={'missing':True};continue
 c=run(flags+[str(s),'-o',str(b)]);R['contracts'][name]={'compile_exit':c['exit']}
 if not c['exit']:R['contracts'][name]['execute_exit']=run([str(b)])['exit']
R['source_binary_input_shared_dependency_hashes']={'recipe':sha256(Path(__file__)),'base_runtime':sha256(BASE/'src/dsp_lab/include/dsp_lab/runtime.hpp'),'inputs':'No audio; retained deterministic C++ contracts','binaries':{p.name:sha256(p)for p in O.glob('*.exe')},'cmsis_arm_math':sha256(Path('/private/tmp/fatstack-r2-cmsis/Include/arm_math.h'))}
R['scalar_metrics']={'patches':len(patches),'patch_failures':sum(x['exit']!=0 for x in R['checks']if x['command'][0]=='patch'),'standalone_pass':sum(x.get('execute_exit')==0 for x in R['standalone'].values()),'standalone_total':len(selected),'contracts_pass':sum(x.get('execute_exit')==0 for x in R['contracts'].values())}
R['status']='complete_with_retained_failures' if R['full_failures'] else 'complete_pass';R['conclusion']='See exact patch failures and candidate header mismatches; no sibling fallback was used.';R['runnable_artifact_path']=str(A/'run.py');write_json(A/'result.json',R)
print(json.dumps(R['scalar_metrics'],indent=2));print(json.dumps(R['comparisons'],indent=2))
