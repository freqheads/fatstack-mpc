"""Cross-link current support-policy wrappers with installed wheel headers, no device actions."""
from pathlib import Path
import datetime,json,os,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-promotion-target-builds')
assert not T.exists() and not(A/'PLAN.json').exists(),'Fresh stage required'
T.mkdir();old=json.loads((R/'experiments/oversampling-fidelity-round3/agents/086/result.json').read_text())
package=json.loads((R/'experiments/oversampling-efficiency-round4/coordinator/results/noise-package.json').read_text());inc=Path(package['installed_include']);assert inc.is_dir()
source=Path('/private/tmp/fatstack-r4-transparency-holds/support/src');prior=Path('/private/tmp/fatstack-r3-086');commands=[];inputs={}
for arch,target,cpu in [('arm32','arm-linux-gnueabihf.2.31','cortex_a17'),('arm64','aarch64-linux-gnu.2.31','cortex_a55')]:
 template=next(x['command']for x in old['commands']if x['label']=='balanced-'+arch+'-sdk-default-compile')
 zig=template[0]
 for mode in ['adaptive','fixed']:
  compile=[v.replace('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include',str(inc)).replace('/private/tmp/fatstack-r3-balanced/src/Fatstack.cpp',str(source/'Fatstack.cpp'))for v in template]
  if mode=='fixed':compile.remove('-DFATSTACK_ISLAND_AUTO=1')
  obj=T/(mode+'-'+arch+'.o');compile[compile.index('-o')+1]=str(obj);objects=[prior/(arch+'-'+stem+kind+'.o')for kind in ['f32','f64']for stem in ['arm_fir_','arm_fir_init_','arm_fir_decimate_','arm_fir_decimate_init_']]
  for p in objects:
   assert sha256(p)==old['sha256'][str(p)],'Vendor object differs from old build'
   inputs[str(p)]=sha256(p)
  link=[zig,'c++','-target',target,'-mcpu='+cpu,'-shared','-Wl,--no-undefined',str(obj),*[str(v)for v in objects],'-o',str(T/(mode+'-'+arch+'.so'))]
  commands.extend([dict(label=mode+'-'+arch+'-compile',argv=compile),dict(label=mode+'-'+arch+'-link',argv=link)])
for p in [*source.glob('*'),*inc.rglob('*.hpp')]:
 if p.is_file():inputs[str(p)]=sha256(p)
inputs[zig]=sha256(zig)
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Fresh cross compile/link of round4 support-policy adaptive and fixed control on both MPC architectures.',commands=commands,locks=inputs,runner=sha256(A/'run.py'),policy='SDK-default contraction, O2, CortexA17 hardfloat and CortexA55; same actual installed private wheel headers. Eight previously built CMSIS F32/F64 objects per target, hashes checked, not freshly compiled vendor sources.',limits=['No target execution, runtime numerical parity, CPU or listening evidence.','Standalone ELF libraries only; not a packaged or installed plugin.','ARM32 backend2 is an experimental study policy, not the released non-CMSIS ARM32 default.'])
write_json(A/'PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'PLAN.json'),commands=[],artifacts=[])
env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR=str(prior/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(T/'zig-local'))
try:
 for item in commands:
  try:
   p=subprocess.run(item['argv'],capture_output=True,text=True,env=env,timeout=120);row=dict(**item,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
  except subprocess.TimeoutExpired as e:
   row=dict(**item,returncode='timeout',stdout=str(e.stdout or ''),stderr=str(e.stderr or ''))
  result['commands'].append(row);write_json(A/'result.json',result);print(item['label'],row['returncode'],flush=True)
  assert row['returncode']==0,row['stderr']
 for p in T.glob('*.so'):
  q=subprocess.run(['file',str(p)],capture_output=True,text=True,check=True);result['artifacts'].append(dict(path=str(p),sha256=sha256(p),file=q.stdout.strip()))
 for path,h in inputs.items():assert sha256(path)==h,'Input changed during build'
 result['status']='complete_compile_link_pass'
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'result.json',result)
