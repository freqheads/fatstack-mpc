"""Same target objects/flags and qualified ELF finalizer; only local controller source differs."""
from pathlib import Path
import datetime,json,os,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[1];T=Path('/private/tmp/fatstack-controller-eligibility-first');assert not(A/'TARGET-BUILD-PLAN.json').exists();valid=json.loads((A/'validation.json').read_text());assert valid['status']=='complete_exact'
old=json.loads((R/'experiments/oversampling-promotion-checks/target-builds/PLAN.json').read_text());commands=[]
for arch in ['arm32','arm64']:
 c=next(v['argv']for v in old['commands']if v['label']=='adaptive-'+arch+'-compile').copy();c=[x.replace('/private/tmp/fatstack-r4-transparency-holds/support/src/Fatstack.cpp',str(T/'src/Fatstack.cpp'))for x in c];c[c.index('-o')+1]=str(T/('adaptive-'+arch+'.o'));l=next(v['argv']for v in old['commands']if v['label']=='adaptive-'+arch+'-link').copy();l=[x.replace('/private/tmp/fatstack-promotion-target-builds/adaptive-'+arch+'.o',str(T/('adaptive-'+arch+'.o')))for x in l];l.insert(l.index('-o'),'/private/tmp/fatstack-arm64-recovery/finalizer-'+arch+'.o');l[l.index('-o')+1]=str(T/('adaptive-'+arch+'.so'));commands.extend([dict(label=arch+'-compile',argv=c),dict(label=arch+'-link',argv=l)])
write_json(A/'TARGET-BUILD-PLAN.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),validation=sha256(A/'validation.json'),source={str(p):sha256(p)for p in(T/'src').glob('*')if p.is_file()},commands=commands,runner=sha256(A/'build_target.py'),policy='Same SDK-default contraction, compiled vendor objects and qualified ELF finalizer as accepted parent; no dependency/header/kernel change.'))
env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-global',ZIG_LOCAL_CACHE_DIR=str(T/'target-zig-local'));result=dict(status='running',commands=[])
try:
 for item in commands:
  p=subprocess.run(item['argv'],env=env,capture_output=True,text=True,timeout=90);result['commands'].append(dict(**item,returncode=p.returncode,stderr=p.stderr));assert p.returncode==0,p.stderr
 result.update(status='built_targets',libraries={arch:dict(path=str(T/('adaptive-'+arch+'.so')),sha256=sha256(T/('adaptive-'+arch+'.so')))for arch in ['arm32','arm64']})
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'target-build.json',result)
print(result['status'])
