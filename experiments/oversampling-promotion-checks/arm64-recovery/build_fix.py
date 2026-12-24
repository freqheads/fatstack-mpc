"""Package shared optional ELF finalizer; relink frozen candidate objects without audio changes."""
from pathlib import Path
import datetime,difflib,json,os,subprocess,zipfile
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-arm64-recovery');D=T/'dsp-lab';base=Path('/private/tmp/fatstack-promotion-deadline-dsp-lab');B='/private/tmp/fatstack-promotion-deadline-build-venv/bin/python';assert not(A/'FIX-BUILD-PLAN.json').exists()
files=['src/dsp_lab/native/elf_dso_finalize.c','src/dsp_lab/cpp.py','pyproject.toml','tests/test_elf_dso_finalize.py','docs/USAGE.md','examples/elf_dso_finalization/library.cpp','examples/elf_dso_finalization/host.c'];patch=''
for name in files:
 p=D/name;prior=(base/name).read_text()if(base/name).exists()else'';patch+=''.join(difflib.unified_diff(prior.splitlines(True),p.read_text().splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(A/'dsp-lab-elf-finalization.patch').write_text(patch)
original=json.loads((R/'experiments/oversampling-promotion-checks/target-builds/PLAN.json').read_text());zig=original['commands'][0]['argv'][0]
write_json(A/'FIX-BUILD-PLAN.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hypothesis='Zig shared link lacks FINI_ARRAY/__cxa_finalize at unload; cached-plan vector destructor registered by__cxa_atexit remains scheduled after dlclose and branches into unmapped code at process exit.',policy='Shared optional ELF finalizer supplies weak hidden DSO handle and fini-array finalize call. Relink exact unchanged candidate/vendor objects; no audio code/arithmetic/default/cache change.',sources={n:sha256(D/n)for n in files},patch=sha256(A/'dsp-lab-elf-finalization.patch'),original_target_plan=sha256(R/'experiments/oversampling-promotion-checks/target-builds/PLAN.json'),runner=sha256(A/'build_fix.py'),acceptance='Normal CRT Linux test, actual minimal broken-versus-fixed target callback counter, actual candidate normal close/unload/process exit and unchanged output. No skipped dlclose/_Exit workaround in repaired plugin/host.'))
result=dict(status='running',commands=[]);env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-global',ZIG_LOCAL_CACHE_DIR=str(T/'fix-zig-local'))
def run(cmd,cwd=None,localenv=None,timeout=180):
 p=subprocess.run([str(x)for x in cmd],cwd=cwd,env=localenv,capture_output=True,text=True,timeout=timeout);row=dict(command=[str(x)for x in cmd],returncode=p.returncode,stdout_tail=p.stdout[-1000:],stderr_tail=p.stderr[-2000:]);result['commands'].append(row);write_json(A/'fix-build.json',result);assert p.returncode==0,row;return p
try:
 run([B,'-m','build','--no-isolation',D]);wheel=next((D/'dist').glob('*.whl'));run([B,'-m','pip','install','--no-index','--no-deps','--force-reinstall',wheel])
 src=Path(run([B,'-c','from dsp_lab.cpp import elf_dso_finalize_source;print(elf_dso_finalize_source())']).stdout.strip());assert sha256(src)==sha256(D/'src/dsp_lab/native/elf_dso_finalize.c')
 with zipfile.ZipFile(wheel)as z:assert z.read('dsp_lab/native/elf_dso_finalize.c')==src.read_bytes()
 for arch,target,cpu in [('arm32','arm-linux-gnueabihf.2.31','cortex_a17'),('arm64','aarch64-linux-gnu.2.31','cortex_a55')]:
  support=T/('finalizer-'+arch+'.o');run([zig,'cc','-target',target,'-mcpu='+cpu,'-std=c11','-O2','-fPIC','-c',src,'-o',support],localenv=env)
  for mode in ['adaptive','fixed']:
   old=next(item['argv']for item in original['commands']if item['label']==mode+'-'+arch+'-link');cmd=old.copy();cmd[cmd.index('-o')+1]=str(T/(mode+'-'+arch+'-finalized.so'));cmd.insert(cmd.index('-o'),str(support));before={x:sha256(x)for x in old if x.endswith('.o')};run(cmd,localenv=env);assert all(sha256(x)==h for x,h in before.items())
 # A small generic C++ static-destructor probe isolates CRT behavior from Fatstack.
 target='aarch64-linux-gnu.2.31';cpu='cortex_a55';common=[zig,'c++','-target',target,'-mcpu='+cpu,'-std=c++17','-O2','-fPIC'];probe=T/'probe.o'
 run([*common,'-c',D/'examples/elf_dso_finalization/library.cpp','-o',probe],localenv=env)
 for label,extra in [('broken',[]),('finalized',[T/'finalizer-arm64.o'])]:run([zig,'c++','-target',target,'-mcpu='+cpu,'-shared',probe,*extra,'-o',T/('probe-'+label+'.so')],localenv=env)
 run([zig,'cc','-target',target,'-mcpu='+cpu,'-O2','-s',D/'examples/elf_dso_finalization/host.c','-ldl','-o',T/'finalizer-probe'],localenv=env)
 testsenv=os.environ.copy();testsenv.update(PYTHONPATH=str(D/'src'),CPLUS_INCLUDE_PATH='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1');run(['/private/tmp/fatstack-1.3-release-venv/bin/python','-m','unittest','discover','-s','tests','-v'],cwd=D,localenv=testsenv)
 result.update(status='built_for_target_validation',wheel_sha256=sha256(wheel),sdist_sha256=sha256(next((D/'dist').glob('*.tar.gz'))),artifacts={p.name:dict(path=str(p),sha256=sha256(p))for p in [*T.glob('*finalized.so'),T/'probe-broken.so',T/'probe-finalized.so',T/'finalizer-probe']})
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'fix-build.json',result)
print(result['status'],result['commands'][-1]['stderr_tail'][-150:],flush=True)
