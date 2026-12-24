import pathlib,shutil,subprocess,json,hashlib,sys,zipfile
root=pathlib.Path(__file__).resolve().parents[2]; out=root/'agents/081'; tmp=pathlib.Path('/private/tmp/fatstack-r2-081'); base=pathlib.Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab'); stage=tmp/'dsp-lab'
if stage.exists():shutil.rmtree(stage)
shutil.copytree(base,stage,ignore=shutil.ignore_patterns('.git','__pycache__','*.egg-info','build','dist','.venv'))
commands=[]; checks=[]
def run(cmd,cwd=None):
 p=subprocess.run(cmd,cwd=cwd,text=True,capture_output=True); commands.append(cmd); return {'command':cmd,'exit':p.returncode,'stdout':p.stdout[-4000:],'stderr':p.stderr[-4000:]}
# Independent reconstruction, preserving rejection records. Duplicate additive baselines are not mergeable as a patch stack.
for n in ['001','023','037','038','041','043','056','062','065']:
 patch=root/'agents'/n/'dsp-lab.patch'; z=run(['patch','--batch','-p1','--forward','-i',str(patch)],stage); z['worker']=n; checks.append(z)
# Inspect source packaging policy on the actual reconstructed proposal tree.
headers=sorted((stage/'src/dsp_lab/include/dsp_lab').glob('runtime*.hpp'))
hashes={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in headers}
compile_checks=[]
inc=['-I'+str(stage/'src/dsp_lab/include'),'-I/private/tmp/fatstack-r2-cmsis/Include','-I/private/tmp/fatstack-r2-cmsis/PrivateInclude','-I/private/tmp/fatstack-r2-cmsis/ComputeLibrary/Include']
flags=['clang++','-std=c++17','-O1','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-DARM_MATH_NEON','-DDISABLEFLOAT16']+inc
for h in ['runtime_fir_f32.hpp','runtime_cmsis_fir_f32.hpp','runtime_tanh_reduced.hpp','runtime_tanh_lut.hpp','runtime_softclip_block.hpp','runtime_extrema.hpp']:
 p=tmp/(h+'.cpp');p.write_text('#include <dsp_lab/'+h+'>\nint main(){return 0;}\n');compile_checks.append(run(flags+['-fsyntax-only',str(p)]))
# Execute independent preserved contracts with the reconstructed include tree.
for n,source in [('001','tests/cpp/fir_f32.cpp'),('037','tests/cpp/reduced_contracts.cpp'),('038','tests/cpp/tanh_lut.cpp'),('043','tests/cpp/block.cpp'),('062','tests/runtime_extrema.cpp')]:
 src=pathlib.Path('/private/tmp/fatstack-r2-'+n+'/dsp-lab')/source
 exe=tmp/('contract-'+n); z=run(flags+[str(src),'-o',str(exe)]);compile_checks.append(z)
 if z['exit']==0:compile_checks.append(run([str(exe)]))
# Vendor-link checks expose API omissions hidden by include-only success.
objects=[str(x) for x in pathlib.Path('/private/tmp/fatstack-r2-023/objects').glob('*.o')]
for n,src in [('023',pathlib.Path('/private/tmp/fatstack-r2-023/dsp-lab/tests/cpp/cmsis_f32.cpp')),('041',pathlib.Path('/private/tmp/fatstack-r2-041/dsp-lab/tests/cpp/state_copy.cpp')),('065',root/'agents/065/contracts.cpp')]:
 exe=tmp/('cmsis-'+n); z=run(flags+[str(src)]+objects+['-o',str(exe)]);compile_checks.append(z)
 if z['exit']==0:compile_checks.append(run([str(exe)]))
wheel=run([sys.executable,'-m','pip','wheel','--no-deps','--no-build-isolation','--no-index','--wheel-dir',str(tmp/'wheel'),str(stage)])
wheel_members=[]
for w in (tmp/'wheel').glob('*.whl'):
 with zipfile.ZipFile(w) as f:wheel_members=f.namelist()
license_cmsis=pathlib.Path('/private/tmp/fatstack-r2-cmsis/LICENSE')
report={'worker_id':'081','question':'Independent generic API/contracts/license/include packaging audit','kind':'audit','status':'completed_with_integration_blockers','method':'Actual private sequential patch reconstruction; native Apple ARM64 standalone include compilation and bounded contract execution; offline wheel build attempt. No timings, full-wrapper test, pin change, SDK or shared checkout edit.','commands':commands,'reconstruction':checks,'compile_checks':compile_checks,'wheel_build':wheel,'wheel_members':wheel_members,'hashes':hashes,'scalar_results':{'patches':len(checks),'patches_nonzero':sum(x['exit']!=0 for x in checks),'compile_and_run_commands':len(compile_checks),'compile_and_run_failures':sum(x['exit']!=0 for x in compile_checks),'wheel_new_header_count':sum('runtime_' in x and x.endswith('.hpp') for x in wheel_members)},'license':{'dsp_lab':'MIT license file and pyproject license-files retained','cmsis_license_exists':license_cmsis.exists(),'cmsis_license_sha256':hashlib.sha256(license_cmsis.read_bytes()).hexdigest() if license_cmsis.exists() else None,'scope':'CMSIS adapters include vendor headers; inspected package-data rules do not vendor CMSIS source or objects. Consumer distributing linked CMSIS must retain its Apache-2.0 notices; no legal opinion.'},'findings':['Offline wheel build blocked because selected interpreter lacks setuptools.build_meta; no installation or network workaround attempted.','065 primeHistory patch fails against056 altered reset context; composed APIs require explicit reconciliation and metadata tests.','Additive patch snapshots overlap (001/023 FIR and037/043 tanh); sequential patch failures retained. Need curated combined source/patch and behavioral integration, not blind concatenation.','Existing setuptools include/dsp_lab/*.hpp package-data matches new top-level headers. Wheel contents checked only if offline build succeeds.','Contracts are split among worker API markdown;056 resetStateIfZero additions have no standalone API document in own patch. Full maintained RUNTIME_DSP reference/index remains promotion work.','No complete shared suite, sdist or consumer interoperability claim from these isolated checks.'],'conclusion':'Private proposals are reusable in intended namespace; publication blocked on curated conflict-free integration and maintained API/test/package acceptance.','limits':['Native standalone checks only; no actual MPC, CPU, listening or complete-plugin fidelity evidence','Reconstruction conflicts can leave upstream version rather than intended modified header; check patch rejection records before interpreting successful compiles.'],'runnable_candidate_path':str(stage)}
for cmd in commands:
 for arg in cmd:
  q=pathlib.Path(arg)
  if q.is_file():report['hashes'][str(q)]=hashlib.sha256(q.read_bytes()).hexdigest()
report['hashes'][str(pathlib.Path(__file__).resolve())]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
report['input_scope']='Deterministic synthetic contract input expressions retained in hashed C++ test sources; no audio inputs.'
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['scalar_results']));print('wheel',wheel['exit']);print([(x.get('worker'),x['exit']) for x in checks]);print([(x['command'][-1],x['exit']) for x in compile_checks])
