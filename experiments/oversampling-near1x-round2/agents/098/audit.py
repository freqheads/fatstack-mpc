"""Read-only Fatstack candidate provenance audit; no compilation or timing."""
from pathlib import Path
import difflib,json,shutil,subprocess
from dsp_lab.provenance import sha256,bundle_hashes,toolchain,write_json
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
r=json.loads((ROOT/'resources.json').read_text())
u=json.loads((ROOT/'coordinator/results/uniform-clip-quality.json').read_text())
checks=[]
def check(label,path,expected):
 p=Path(path); actual=sha256(p) if p.is_file() else None
 checks.append(dict(label=label,path=str(p),expected=expected,actual=actual,passed=actual==expected))
check('uniform_original_executed_recipe',ROOT/'coordinator/source-snapshots/uniform_clip-first.py',u['hashes']['recipe'])
check('uniform_source',Path(u['candidate']).parent/'src/LimiterIsland.h',u['hashes']['source'])
check('uniform_binary',u['candidate'],u['hashes']['binary'])
old=(ROOT/'coordinator/source-snapshots/uniform_clip-first.py').read_text()
new=(ROOT/'coordinator/uniform_clip.py').read_text()
diff=list(difflib.unified_diff(old.splitlines(),new.splitlines()))
recipe_labels_only=old.replace('a/bounded/Fatstack.cpp','a/bounded/LimiterIsland.h').replace('b/uniform/Fatstack.cpp','b/uniform/LimiterIsland.h')==new
receipts=[]
for receipt in [Path(r['cmsis_objects']),Path('/private/tmp/fatstack-r2-023/objects/build.json')]:
 d=json.loads(receipt.read_text()); receipts.append({'path':str(receipt),'sha256':sha256(receipt),'keys':list(d),'commands':d.get('commands',d.get('compile_commands'))})
 for key,value in d.items():
  if isinstance(value,dict) and ('hash' in key or 'sha256' in key):
   for name,digest in value.items():
    if not isinstance(digest,str) or len(digest)!=64: continue
    p=Path(name)
    if not p.is_absolute():
     p=(Path(r['cmsis_f32_source_cache'] if '023' in str(receipt) else r['cmsis_checkout'])/name) if name.startswith(('Source/','Include/','PrivateInclude/','ComputeLibrary/','LICENSE')) else receipt.parent/name
    check(str(receipt)+':'+key,p,digest)
 for obj in d.get('objects',[]):check('receipt_object',obj['path'],obj['sha256'])
# Capture all actual explicit link objects, include headers and source units, regardless of receipt shape.
inputs={}; include_bundles={}
for cmd in u['commands']:
 for arg in cmd:
  p=Path(arg)
  if p.is_file() and p.suffix in ('.o','.cpp'): inputs[str(p)]=sha256(p)
  if arg.startswith('-I'):
   inc=Path(arg[2:])
   if inc.is_dir() and 'dsp_lab/include' in str(inc): include_bundles[str(inc)]=bundle_hashes(inc)
compiler=Path(shutil.which('clang++')).resolve()
version=subprocess.run([str(compiler),'--version'],capture_output=True,text=True,check=True).stdout
# Repeat recorded worker001 compiler/object receipts against bytes now present.
a=json.loads((ROOT/'agents/001/result.json').read_text())
check('worker001_compiler',a['compiler_executable']['path'],a['compiler_executable']['sha256'])
for path,digest in a['cmsis_object_hashes'].items():check('worker001_object',path,digest)
cache=json.loads((ROOT/'cmsis-source-cache-verification.json').read_text())
cache_files={name:sha256(Path(cache['cache'])/name) for name in cache['verified_files']}
failures=[x for x in checks if not x['passed']]
result={'worker_id':'098','question':'Source/header/compiler/CMSIS object provenance for new builds and remaining reproducibility gaps','kind':'audit','status':'complete_with_gaps','method':'Read-only current-byte rehash with DSP Lab provenance APIs; compare retained receipts, original uniform executed recipe, explicit link objects and private shared include trees. No rebuild/audio/timing.','commands':[r['python']+' '+str(Path(__file__).resolve()),*u['commands']],'source_binary_hash_checks':checks,'actual_link_inputs_sha256':inputs,'actual_shared_include_bundles_sha256':include_bundles,'cmsis_receipts':receipts,'audit_recipe_sha256':sha256(Path(__file__)),'cmsis_cache_current_sha256':cache_files,'cmsis_official_pin':cache['revision'],'official_cache_verification_scope':'Root receipt verifies67 files against pinned tree. This audit independently rehashes those67 current files and compares receipt source hashes; does not rerun Git/tree authentication.','compiler':{'path':str(compiler),'sha256':sha256(compiler),'version':version},'dsp_lab':toolchain(),'uniform_recipe_diff':diff,'uniform_recipe_labels_only':recipe_labels_only,'scalarresults':{'hash_checks':len(checks),'hash_checks_pass':len(checks)-len(failures),'hash_checks_failed':len(failures),'cmsis_current_files':len(cache_files),'explicit_link_inputs':len(inputs),'shared_include_roots':len(include_bundles)},'failures':failures,'input_hashes':'No audio generated or rerendered. Input-generation provenance remains in original reports; not independently validated here.','conclusion':'Uniform recipe/source/binary mapping checked directly. Explicit source, object and shared-header bytes are retained here, but byte hashing is not proof that all were the original compiler inputs.','limits':['No build or dependency-preprocessor closure was run; system SDK/libc++ and SDK framework transitive headers, linker/runtime and deployment target are not exhaustively frozen.','Existing objects were not rebuilt; object receipts plus current hashes do not prove source-to-object derivation independently.','Include ordering spans five mutable private DSP Lab roots and the installed package (six roots total); current bundle hashes freeze observed bytes, not historical resolution.','CMSIS cache is partial; root official-tree receipt is retained evidence, not full repository checkout verification by this audit.','No CPU, fidelity, exact output, hardware or listening conclusion. Native Apple ARM64 candidate scope only.'],'runnable_candidate_path':u['candidate']}
write_json(OUT/'result.json',result)
print(json.dumps(result['scalarresults']));print('labels_only',recipe_labels_only);print('failures',failures[:3])
