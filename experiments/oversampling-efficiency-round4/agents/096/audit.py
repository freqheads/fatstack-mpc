from pathlib import Path
import json, zipfile, tarfile, hashlib, subprocess, os, re
from dsp_lab.provenance import sha256, write_json
B=Path('experiments/oversampling-efficiency-round4'); O=B/'agents/096'; T=Path('/private/tmp/fatstack-r4-096')
x=json.loads((B/'coordinator/results/noise-package.json').read_text()); p=json.loads((B/'coordinator/noise-package-plan.json').read_text()); stage=Path('/private/tmp/fatstack-r4-noise-package'); tree=stage/'dsp-lab'; inc=Path(x['installed_include'])
r={'id':'096','status':'complete_with_explicit_limits','plan_sha256':sha256(O/'PLAN.json'),'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/096/audit.py'],'input_hashes':{},'checks':{},'gaps':[]}
for f in ['coordinator/results/noise-package.json','coordinator/noise-package-plan.json','coordinator/package_noise_holds.py','coordinator/results/noise-holds.json','coordinator/noise-holds-plan.json','coordinator/noise_holds.py','coordinator/results/planned-package.json','agents/071/result.json','agents/073/result.json','agents/079/result.json']:
 q=B/f;r['input_hashes'][str(q)]=sha256(q)
r['checks']['root_package_plan_hash_matches']=sha256(B/'coordinator/noise-package-plan.json')==x['plan_sha256']
r['checks']['package_recipe_matches_plan']=sha256(B/'coordinator/package_noise_holds.py')==p['recipe_sha256']
r['checks']['source_report_matches_plan']=sha256(B/'coordinator/results/noise-holds.json')==p['source_build_report_sha256']
wheel,=list((stage/'dist').glob('*.whl')); sdist,=list((stage/'dist').glob('*.tar.gz'))
r['archives']={str(wheel):sha256(wheel),str(sdist):sha256(sdist)}
r['checks']['archive_hashes_match']=sha256(wheel)==x['package_closure']['wheel_sha256'] and sha256(sdist)==x['package_closure']['sdist_sha256']
headers=[]
with zipfile.ZipFile(wheel) as w,tarfile.open(sdist) as s:
 names=s.getnames()
 for q in sorted((tree/'src/dsp_lab/include').rglob('*.hpp')):
  rel=q.relative_to(tree/'src'); sn=next(n for n in names if n.endswith('/src/'+str(rel)))
  h=sha256(q); installed=inc/q.relative_to(tree/'src/dsp_lab/include')
  headers.append({'header':str(rel),'sha256':h,'wheel_matches':h==hashlib.sha256(w.read(str(rel))).hexdigest(),'sdist_matches':h==hashlib.sha256(s.extractfile(sn).read()).hexdigest(),'installed_matches':h==sha256(installed),'plan_matches':h==p['source_hashes'][str(q.relative_to(tree))]})
 docs=['docs/proposals/planned-history.md','docs/proposals/configure-token.md','docs/proposals/lived-unsafe-extrema.md','docs/proposals/planar-output-view.md','examples/runtime_planned_history.cpp','docs/proposals/lti-variation-guard.md','examples/runtime_lti_variation_guard.cpp']
 r['sdist_contracts_examples']={d:any(n.endswith('/'+d) for n in names) for d in docs}
r['headers']=headers;r['checks']['all_30_headers_byte_identical']=len(headers)==30 and all(all(v for k,v in a.items() if k.endswith('_matches')) for a in headers)
r['libraries']=[];r['source_hashes']={}; vendors={}
for c in x['commands']:
 cmd=c['command']
 if '-dynamiclib' not in cmd:continue
 out=Path(cmd[cmd.index('-o')+1]); key=out.stem.removeprefix('wheel-'); rec=x['libraries'][key]; includes=[v for v in cmd if v.startswith('-I')]; generic=[v for v in includes if 'dsp-lab' in v or 'site-packages/dsp_lab' in v]
 sources=[Path(v) for v in cmd if v.endswith('.cpp')]; objs=[Path(v) for v in cmd if v.endswith('.o')]
 for q in sources:
  for a in q.parent.iterdir():
   if a.is_file():r['source_hashes'][str(a)]=sha256(a)
 for q in objs:vendors[str(q)]={'sha256':sha256(q)}
 r['libraries'].append({'variant':key,'command':cmd,'exit':c['exit'],'binary_sha256':sha256(out),'binary_hash_matches':sha256(out)==rec['wheel_sha256'],'source_binary_hash_matches':sha256(Path(rec['source']))==rec['source_sha256'],'generic_includes':generic,'wheel_only_generic_include':generic==['-I'+str(inc)],'full_consumer_translation_units':[str(q) for q in sources],'vendor_objects':[str(q) for q in objs],'arithmetic_policy':'off/no-fast-math' if '-ffp-contract=off' in cmd else 'native wrapper SDK default; vendor objects remain off/no-fast-math'})
r['checks']['eight_complete_consumer_recipes']=len(r['libraries'])==8 and all(a['exit']==0 and a['wheel_only_generic_include'] and a['binary_hash_matches'] and a['source_binary_hash_matches'] and len(a['vendor_objects'])==8 and len(a['full_consumer_translation_units'])==1 for a in r['libraries'])
prior=json.loads((B/'agents/071/result.json').read_text());priorobjs=prior['linked_vendor_objects']
for q,v in vendors.items():v['matches_worker071']=v['sha256']==priorobjs[q]['current_sha256']
r['vendor_objects']=vendors
r['vendor_policy']='Four f64 objects built through zig cc; four f32 through clang; both retain -O2 -ffp-contract=off -fno-fast-math. Native SDK-default wrapper is a mixed policy with these fixed vendor objects, not a freshly rebuilt all-default vendor cohort.'
r['checks']['vendor_hashes_match071']=len(vendors)==8 and all(v['matches_worker071'] for v in vendors.values())
# Dependency-only traversal of the actual complete wrapper, no compile/link/render.
cmd=r['libraries'][0]['command']; clean=[];i=0
while i<len(cmd):
 v=cmd[i]
 if v=='-o':i+=2;continue
 if v in ['-shared','-dynamiclib'] or v.endswith('.o'):i+=1;continue
 clean.append(v);i+=1
env=os.environ.copy()
for k in ['CPATH','CPLUS_INCLUDE_PATH','C_INCLUDE_PATH','OBJC_INCLUDE_PATH']:env.pop(k,None)
pos=clean+['-M','-MF',str(T/'wrapper.d')]
pout=subprocess.run(pos,capture_output=True,text=True,env=env)
dep=(T/'wrapper.d').read_text() if (T/'wrapper.d').exists() else ''
neg=[v for v in clean if v!='-I'+str(inc)]+['-E','-o','/dev/null']
nout=subprocess.run(neg,capture_output=True,text=True,env=env)
r['dependency_probe']={'positive_command':pos,'positive_exit':pout.returncode,'positive_stderr':pout.stderr,'dependency_file':str(T/'wrapper.d'),'dependency_sha256':sha256(T/'wrapper.d'),'installed_include_referenced':str(inc) in dep,'private_source_header_referenced':any(s in dep for s in ['/fatstack-r4-noise-package/dsp-lab/','/fatstack-r4-transparency-holds/dsp-lab/']),'negative_command':neg,'negative_exit':nout.returncode,'negative_stderr':nout.stderr,'negative_rejected_missing_dsp_lab':nout.returncode!=0 and 'dsp_lab/' in nout.stderr and 'file not found' in nout.stderr}
r['checks']['one_full_consumer_dependency_positive_and_negative']=pout.returncode==0 and r['dependency_probe']['installed_include_referenced'] and not r['dependency_probe']['private_source_header_referenced'] and r['dependency_probe']['negative_rejected_missing_dsp_lab']
r['source_fallback_census']={q:[line for line in Path(q).read_text().splitlines() if '__has_include' in line or re.search(r'#\s*include.*(\.\./|/private/|/Users/)',line)] for q in r['source_hashes'] if Path(q).suffix in ['.h','.hpp','.cpp']}
r['retained_package_comparison']={'records':len(x['cases']),'word_exact':sum(c['metrics']['unequal_float_words']==0 for c in x['cases']),'matching_waveform_hashes':sum(c['hashes']['source']==c['hashes']['wheel'] for c in x['cases']),'policies':sorted(set(c['variant'] for c in x['cases'])),'factors':sorted(set(c['factor'] for c in x['cases'])),'blocks':sorted(set(c['block'] for c in x['cases'])),'scope':'Retained complete consumer source-versus-wheel result, not a new render or changed-algorithm fidelity comparison.'}
y=json.loads((B/'coordinator/results/noise-holds.json').read_text());r['retained_source_gate_distinction']=y['summary']
r['gate_meaning']='Package source/wheel all320 word exact. Changed adaptive versus fixed uses engineering screens: per long/support 640 adaptive cases screen-pass but only160 word-exact; fixed640/640 exact. Engineering screens are not hearing acceptance or formal transparency. Same-factor/package preservation does not prove fidelity improvement over1x.'
r['retained_suite']={'exit':x['shared_suite']['exit'],'tail':x['shared_suite']['stderr'][-230:]}
r['gaps']=['No new builds, waveform renders, suites or CPU clocks run. Positive/negative probes preprocess one complete long-adaptive-off wrapper only; other seven recipes inspected and artifact hashes checked.','Native arm64 macOS wrapper runtime results do not establish MPC Linux ARM runtime or device/hardware/listening qualification. Target ELF linking, where available elsewhere, only establishes linkability.','No source fallback found in examined wrapper files or actual positive dependency traversal; this is bounded to the retained recipes, not arbitrary build environments.','Native SDK-default wrappers link contraction-off vendor objects; do not describe them as wholly default-policy vendor rebuilds.','Private proposal package remains unpinned/unpublished; wheel byte closure does not authorize dependency upgrade, production promotion or installation.']
r['jobs_running']=False
r['checks_passed']=sum(r['checks'].values());r['checks_total']=len(r['checks']);write_json(O/'result.json',r)
print(json.dumps({'checks':r['checks'],'headers':len(headers),'libraries':len(r['libraries']),'package':r['retained_package_comparison'],'negative':r['dependency_probe']['negative_stderr'][:450]},indent=2))
