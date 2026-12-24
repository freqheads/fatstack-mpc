"""Private package boundary for the numerical-floor and support-hold Fatstack derivatives, no CPU study."""
from pathlib import Path
import json,os,shutil,subprocess,sys,tarfile,zipfile,datetime,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=Path('/private/tmp/fatstack-r4-noise-package');REPORT=HERE/'results/noise-package.json';BUILD_PYTHON='/private/tmp/fatstack-r3-package-venv/bin/python'
assert not OUT.exists() and not REPORT.exists();OUT.mkdir();ORIGINAL=Path('/private/tmp/fatstack-r4-transparency-holds');tree=OUT/'dsp-lab'
shutil.copytree(ORIGINAL/'dsp-lab',tree,ignore=shutil.ignore_patterns('build','dist','*.egg-info','__pycache__','.git'))
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Build wheel+sdist offline from copied actual private DSP Lab tree; install wheel alone in fresh venv; compile all eight long/support wrapper libraries using only installed generic headers; compare source/wheel complete outputs; run shared suite.','controls':'Known regressions, not fresh holdout: four original workloads plus mono_hot,48k,37/511callbacks,1/2/4/8factors,events,bothwrapperpolicies,long/support,adaptive/fixed.','source_build_report_sha256':sha256(HERE/'results/noise-holds.json'),'source_hashes':{str(p.relative_to(tree)):sha256(p)for p in tree.rglob('*')if p.is_file()},'recipe_sha256':sha256(Path(__file__)),'limits':['Private unpinned/unpublished proposal, no consumer upgrade.','Full shared suite may exercise timing API functionality; no performance measurements or CPU acceptance here.','No MPC/ARM execution or listening.','Historical host source-label erratum remains explicit; no old records rewritten.']};write_json(HERE/'noise-package-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'noise-package-plan.json'),'commands':[],'cases':[]}
def run(command,**kwargs):
 p=subprocess.run(command,capture_output=True,text=True,**kwargs);r={'command':command,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};result['commands'].append(r);write_json(REPORT,result);assert p.returncode==0,p.stderr;return r
try:
 run([BUILD_PYTHON,'-m','build','--no-isolation','--outdir',str(OUT/'dist')],cwd=tree)
 wheel,=(OUT/'dist').glob('*.whl');sdist,=(OUT/'dist').glob('*.tar.gz');headers=sorted((tree/'src/dsp_lab/include').rglob('*.hpp'))
 with zipfile.ZipFile(wheel)as w,tarfile.open(sdist)as t:
  wn=set(w.namelist());sn=t.getnames();missing_wheel=[str(p.relative_to(tree/'src'))for p in headers if str(p.relative_to(tree/'src'))not in wn];missing_sdist=[str(p.relative_to(tree))for p in headers if not any(n.endswith('/'+str(p.relative_to(tree)))for n in sn)]
  proposal_paths=['docs/proposals/planned-history.md','docs/proposals/configure-token.md','docs/proposals/lived-unsafe-extrema.md','docs/proposals/planar-output-view.md','examples/runtime_planned_history.cpp','docs/proposals/lti-variation-guard.md','examples/runtime_lti_variation_guard.cpp'];missing_proposals=[p for p in proposal_paths if not any(n.endswith('/'+p)for n in sn)]
 assert not missing_wheel and not missing_sdist and not missing_proposals
 result['package_closure']={'headers':len(headers),'missing_wheel':missing_wheel,'missing_sdist':missing_sdist,'missing_contracts_examples':missing_proposals,'wheel_sha256':sha256(wheel),'sdist_sha256':sha256(sdist)}
 run([sys.executable,'-m','venv',str(OUT/'wheel-venv')]);wheel_python=str(OUT/'wheel-venv/bin/python');run([wheel_python,'-m','pip','install','--no-index','--no-deps',str(wheel)])
 include=Path(run([wheel_python,'-c','from pathlib import Path;import dsp_lab;print(Path(dsp_lab.__file__).parent/"include")'])['stdout'].strip());assert 'site-packages'in str(include)
 assert all(sha256(p)==sha256(include/p.relative_to(tree/'src/dsp_lab/include'))for p in headers);result['installed_include']=str(include)
 libraries={}
 for record in json.loads((HERE/'results/noise-holds.json').read_text())['commands']:
  command=record['argv']
  if '-dynamiclib'not in command:continue
  cmd=[v for v in command if not(v.startswith('-I')and'/dsp-lab/'in v)];cmd.insert(1,'-I'+str(include));assert not any(v.startswith('-I')and'/dsp-lab/'in v for v in cmd)
  old=Path(cmd[cmd.index('-o')+1]);key=old.parent.name+'-'+old.stem;new=OUT/('wheel-'+key+'.dylib');cmd[cmd.index('-o')+1]=str(new);run(cmd);libraries[key]=(old,new)
 assert set(libraries)=={hold+'-'+variant+'-'+policy for hold in ['long','support']for variant in ['adaptive','fixed']for policy in ['off','sdkdefault']}
 result['libraries']={name:{'source':str(old),'wheel':str(new),'source_sha256':sha256(old),'wheel_sha256':sha256(new)}for name,(old,new)in libraries.items()}
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']:
  x,controls=recipe.workload('busy_transients'if name=='mono_hot'else name,48000)
  if name=='mono_hot':x[:,1]=x[:,0]
  for block in [37,511]:
   for factor in ['1x','2x','4x','8x']:
    for mode,(old,new)in libraries.items():
     def render(binary):return recipe.study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=binary),x,48000,block,controls,factor,True)[0]
     a,b=render(old),render(new);metric=recipe.study.score(a,b,48000);result['cases'].append({'workload':name,'block':block,'factor':factor,'variant':mode,'metrics':metric,'hashes':{'source':hashlib.sha256(a.tobytes()).hexdigest(),'wheel':hashlib.sha256(b.tobytes()).hexdigest()}});assert metric['unequal_float_words']==0
  write_json(REPORT,result);print(name,len(result['cases']),flush=True)
 env=os.environ.copy();env['PYTHONPATH']=str(tree/'src');env['CPLUS_INCLUDE_PATH']='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1'
 result['shared_suite']=run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=tree,env=env)
 result['summary']={'records':len(result['cases']),'exact':sum(r['metrics']['unequal_float_words']==0 for r in result['cases'])};result['status']='complete'
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(REPORT,result)
print(result.get('summary'),flush=True)
