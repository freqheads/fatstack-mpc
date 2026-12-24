"""Study-specific byte census using DSP Lab provenance; never executes plugins."""
from pathlib import Path
import json,sys,shutil,collections,zipfile,tarfile,hashlib
ROOT=Path(__file__).resolve().parents[4]; C=ROOT/'experiments/oversampling-efficiency-round4/coordinator'; OUT=Path(__file__).parent
sys.path.insert(0,'/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
checks=[]
def check(p,expected,origin):
 p=Path(p); actual=sha256(p) if p.is_file() else None
 checks.append(dict(path=str(p),expected=expected,actual=actual,status='missing' if actual is None else 'match' if actual==expected else 'mismatch',origin=origin))
def plan(n,base):
 d=json.loads((C/n).read_text())
 for k,h in d.get('source_hashes',{}).items():
  resolved=ROOT/'experiments/adaptive-oversampling/host.cpp' if k=='host.cpp' else Path(base)/k
  for suffix in ['attempt1','attempt2','retry3']:
   if n=='prospective-host-plan-'+suffix+'.json' and k in ['prospective_host.cpp','qualify_prospective_host.py']:
    resolved=resolved.with_name(resolved.stem+'-'+suffix+resolved.suffix)
  check(resolved,h,n)
 return d
holds=plan('noise-holds-plan.json','/private/tmp/fatstack-r4-transparency-holds')
noise=plan('noise-package-plan.json','/private/tmp/fatstack-r4-noise-package/dsp-lab')
planned=plan('planned-package-plan.json','/private/tmp/fatstack-r4-planned-package/dsp-lab')
for n in ['final-process-host-plan.json','prospective-host-plan.json','prospective-host-plan-attempt1.json','prospective-host-plan-attempt2.json','prospective-host-plan-retry3.json']:
 d=plan(n,C)
 for label,p in d.get('plugins',{}).items():check(p['path'],p['sha256'],n+':'+label)
for n,base in [('results/noise-holds.json','/private/tmp/fatstack-r4-transparency-holds'),('results/noise-package.json','/private/tmp/fatstack-r4-noise-package'),('results/planned-package.json','/private/tmp/fatstack-r4-planned-package')]:
 d=json.loads((C/n).read_text());check(C/Path(n).name.replace('.json','-plan.json'),d['plan_sha256'],n+':plan')
 # Noise result names differ from plan names; correct explicitly.
 checks.pop();check(C/({'results/noise-holds.json':'noise-holds-plan.json','results/noise-package.json':'noise-package-plan.json','results/planned-package.json':'planned-package-plan.json'}[n]),d['plan_sha256'],n+':plan')
 for k,v in d.get('libraries',{}).items():
  if isinstance(v,str): check(Path(base)/k,v,n+':libraries')
  elif isinstance(v,dict):
   p=v.get('path');h=v.get('sha256')
   if p and h:check(p,h,n+':libraries')
   for label in ['source','wheel']:
    if label in v and label+'_sha256' in v:check(v[label],v[label+'_sha256'],n+':libraries:'+label)
 for key in ['wheel','sdist']:
  h=d.get('package_closure',{}).get(key+'_sha256')
  files=list((Path(base)/'dist').glob('*.whl' if key=='wheel' else '*.tar.gz'))
  if h and len(files)==1:check(files[0],h,n+':'+key)
cor=json.loads((C/'results/host-source-correction.json').read_text())
for k in ['actual_translation_unit','included_base','historical_binary']:check(cor[k]['path'],cor[k]['sha256'],'historical:'+k)
check(ROOT/'experiments/stable-oversampling/results/build.json',cor['original_build_receipt_sha256'],'historical:original receipt')
trim=json.loads((C/'results/output-trim-host-correction.json').read_text())
for k,v in trim['preserved_attempt1'].items():
 if isinstance(v,dict):check(C/v['path'],v['sha256'],'Output attempt1:'+k)
# Original receipt independently binds true TU and binary, not just correction labels.
build=json.loads((ROOT/'experiments/stable-oversampling/results/build.json').read_text())
write_json(OUT/'historical-build-fields.json',{k:v for k,v in build.items() if 'host' in k or 'bin' in k})
# Existing pre-output plan has report/recipe anchors as well as source trees.
for n,report,recipe in [('noise-package-plan.json','results/noise-holds.json','package_noise_holds.py'),('planned-package-plan.json','results/planned-history.json','package_planned_history.py')]:
 d=json.loads((C/n).read_text());check(C/report,d['source_build_report_sha256'],n+':report');check(C/recipe,d['recipe_sha256'],n+':recipe')
# Independent current byte census, explicitly observed after historical runs.
observed={}
for base in ['/private/tmp/fatstack-r4-transparency-holds','/private/tmp/fatstack-r4-noise-package','/private/tmp/fatstack-r4-process-host-final','/private/tmp/fatstack-r4-001']:
 b=Path(base)
 for p in b.rglob('*'):
  if p.is_file() and (p.suffix in ['.dylib','.h','.hpp'] or p.name in ['host','corrupt','partial']) and not any(t in p.parts for t in ['build','wheel-venv','__pycache__']):observed[str(p)]={'sha256':sha256(p),'bytes':p.stat().st_size}
for p in [C/'process_call_host_final.cpp',C/'prospective_host.cpp',ROOT/'experiments/stable-oversampling/auto_host.cpp',ROOT/'experiments/adaptive-oversampling/host.cpp']:
 observed[str(p)]={'sha256':sha256(p),'bytes':p.stat().st_size}
write_json(OUT/'observed-byte-census.json',{'classification':'post-run observed census; not immutable pre-output or final execution lock','excludes':'Mutable future CPU protocol and plans deliberately excluded','files':observed})
p=Path('/private/tmp/fatstack-r4-095/negative-copy.hpp');src=Path('/private/tmp/fatstack-r4-transparency-holds/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp');shutil.copyfile(src,p);before=sha256(p);p.write_bytes(p.read_bytes()+b'\n// 095 owned mutation negative\n');negative={'source':str(src),'copy':str(p),'expected':before,'mutated':sha256(p),'rejected':sha256(p)!=before}
write_json(OUT/'checks.json',checks)
counts=dict(collections.Counter(x['status'] for x in checks));fail=[x for x in checks if x['status']!='match']
final=json.loads((C/'results/final-process-host.json').read_text())
result={'id':'095','status':'complete_bounded_audit','counts':counts,'checks':len(checks),'observed_files':len(observed),'negative_control':negative,'nonmatching_checks':fail,'final_host_result_observed':final['status'],'final_execution_lock':'No root *lock* file present at audit; observed census cannot establish pre-execution final lock','historical_correction':'True TU auto_host.cpp and included host.cpp checked separately; original build receipt path may be absent, reported honestly','Output_correction':'-24+36*n: .5=-6dB,2/3=0dB,.7=+1.2dB; attempt1 archives checked. Partition attempt2 archived; final host union of nominal boundaries and events must be retained.','policy_amendment':'reference floor 1e-6 relaxes low-level predicate to relativeBudget*max(peak,1e-6), maximum allowance2.5e-10; absolute2e-5 cap unchanged, generic default floor0. Long250ms/support81 frozen together. Not hearing/formal proof.','lock_separation':'Original plan source hashes checked; observed binary/census report is post-run. No mutable future CPU protocol in immutable candidate lock.','limits':['No audio rendered, plugins executed, builds, timing, network, Git or device operations','No ARM/MPC/listening/fidelity/CPU acceptance claim','Temporary paths available only at observation; concurrent root work may supersede final host result','This checks selected actual root candidate/package/final-host plans and archived attempts, not every campaign worker lock'],'command':'python3 experiments/oversampling-efficiency-round4/agents/095/audit.py','no_jobs':True}
write_json(OUT/'result.json',result)
print(json.dumps({'counts':counts,'checks':len(checks),'observed_files':len(observed),'fail':fail,'negative':negative,'final_host_result':final['status']},indent=2))
