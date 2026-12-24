"""Bounded final default-binary regression and schema/resource lineage audit."""
import hashlib,json,re,subprocess
from pathlib import Path
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent
STUDY=HERE.parents[1]
ROOT=STUDY.parents[1]
TMP=Path('/private/tmp/fatstack-r3-085');TMP.mkdir(exist_ok=True)
RES=json.loads((STUDY/'resources.json').read_text())
RELEASE=Path('/private/tmp/fatstack-1.3.0/Fatstack')
HOST=Path('/private/tmp/fatstack-stable-island-final/contracts')
names=['guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous']
commands=[];failures=[];rows=[];lineage={};hashes={}

def digest(p):
 p=Path(p);h=sha256(p);hashes[str(p)]=h;return h

def schema(text):
 # Preserve full constructor statements, including source-defined IDs/ranges,
 # meter loops and factory programs, instead of guessing IDs from UI labels.
 return text[text.index('        using namespace mpc;',text.index('FatstackSkin()')):text.index('\n    }',text.index('FatstackSkin()'))]

baseline_schema=schema((RELEASE/'src/Fatstack.cpp').read_text())
expected_ids=['output','fatness','color','gain','oversampling','auto_gain','mix',
 'meter_in_l','meter_in_r','meter_out_l','meter_out_r','clip_in_l','clip_in_r',
 'clip_out_l','clip_out_r','ui_oversampling_menu','ui_mix_popup']
digest(RELEASE/'src/Fatstack.cpp');digest(RES['released']);digest(HOST)
digest(ROOT/'experiments/stable-oversampling/contracts.cpp')
digest(ROOT/'experiments/adaptive-oversampling/host.cpp')
digest(STUDY/'resources.json');digest(__file__)
for name in names:
 c=RES['round3_candidates'][name];stage=Path(c['default']).parent
 report=STUDY/c['report'];d=json.loads(report.read_text());digest(report)
 command=next(x for x in d['commands'] if isinstance(x,list) and '-dynamiclib' in x and c['default'] in x)
 # A real compiler preprocessing pass under the recorded default flags verifies
 # the guards, including included headers; no build or source mutation needed.
 pp=[];skip=False
 for v in command:
  if skip:skip=False;continue
  if v=='-o':skip=True;continue
  if v in ('-dynamiclib','-shared') or v.endswith('.o'):continue
  pp.append(v)
 out=TMP/(name+'.ii');pp+=['-E','-P','-o',str(out)];commands.append(pp)
 p=subprocess.run(pp,capture_output=True,text=True)
 text=out.read_text() if p.returncode==0 else ''
 if p.returncode:failures.append({'stage':name,'preprocess_returncode':p.returncode,'stderr':p.stderr})
 src=(stage/'src/Fatstack.cpp').read_text()
 schema_equal=schema(src)==baseline_schema
 if not schema_equal:failures.append({'stage':name,'error':'schema constructor differs from release'})
 residual=[v for v in ['commonCore.publicRateNotify','island.rateChanged','island.reserve(', 'commonCore.prepare(', 'island.begin(', 'FatstackLimiterIsland island'] if v in text]
 if residual:failures.append({'stage':name,'residual_experiment_tokens':residual})
 all_source={str(f):digest(f) for f in sorted((stage/'src').rglob('*')) if f.is_file()}
 for value in command:
  if value.endswith('.o') and Path(value).is_file():digest(value)
  if value.startswith('-I') and 'dsp-lab' in value:
   for dependency in sorted(Path(value[2:]).rglob('*')):
    if dependency.is_file():digest(dependency)
 bh=digest(c['default'])
 recorded=d.get('hashes',{})
 recorded_source=recorded.get('source',recorded.get(str(stage/'src/Fatstack.cpp')))
 # These three recipes assign p=src/LimiterIsland.h before recording sha256(p).
 source_receipt_path=stage/'src'/('LimiterIsland.h' if name in ['guardband','balanced','balanced_contiguous'] else 'Fatstack.cpp')
 recorded_binary=recorded.get('default',recorded.get(c['default']))
 lineage[name]={'build_report':str(report),'recorded_default_build_command':command,
  'source_hashes':all_source,'default_binary_sha256':bh,
  'source_receipt_path':str(source_receipt_path),
  'source_receipt_match':None if recorded_source is None else recorded_source==sha256(source_receipt_path),
  'binary_receipt_match':None if recorded_binary is None else recorded_binary==bh,
  'default_command_has_island_macro':any(v.startswith('-DFATSTACK_LIMITER_ISLAND') for v in command),
  'preprocessor_returncode':p.returncode,'preprocessed_sha256':digest(out) if out.exists() else None,
  'guarded_experiment_tokens_remaining':residual,'schema_constructor_release_exact':schema_equal,
  'schema_sha256':hashlib.sha256(schema(src).encode()).hexdigest(),
  'compiled_out_state_policy':'adaptiveGraph=false, pendingAdaptive=false' in text,
  'source_state_framing_differs_from_release':'FSAC-aware extension retained; no chunk-byte equality claim'}
 if lineage[name]['source_receipt_match'] is False or lineage[name]['binary_receipt_match'] is False:
  failures.append({'stage':name,'error':'build receipt source/binary identity mismatch'})

libraries={n:RES['round3_candidates'][n]['default'] for n in names}
package_hash_receipts=[]
for filename in ['late-packages.json','coherent-contiguous-package.json']:
 report=STUDY/'coordinator/results'/filename;digest(report)
 for package,info in json.loads(report.read_text())['packages'].items():
  for label,lib in info['libraries'].items():
   if label=='default' or label.endswith(':default'):
    key=package+':'+label+':wheel';libraries[key]=lib['wheel']
    match=digest(lib['wheel'])==lib['wheel_sha256']
    package_hash_receipts.append({'library':key,'matches_package_build_receipt':match})
    if not match:failures.append({'stage':key,'error':'wheel-built binary changed'})
  for artifact in info['artifacts']:digest(artifact)

for rate in [44100,48000]:
 t=signals.time_axis(rate,16384)
 x=signals.stereo(signals.tone(t,1319.37,.35)+signals.normal_noise(.11,len(t),seed=rate),signals.tone(t,11379.1,.17))
 x[3000:4200]=0;x[14500:]=0;x[3199,0]=np.nan;x[5907,1]=np.inf;x[8400,0]=-np.inf
 data=x.astype('<f4').tobytes();ih=hashlib.sha256(data).hexdigest()
 (TMP/('input-'+str(rate)+'.f32')).write_bytes(data)
 for name,lib in libraries.items():
  if ':wheel' in name and rate!=48000:continue
  for block in [37,511]:
   for factor in range(4):
    command=[str(HOST),RES['released'],lib,str(rate),str(block),str(factor),'1',str(len(x))]
    commands.append(command);p=subprocess.run(command,input=data,capture_output=True)
    try:metrics=json.loads(p.stdout)
    except Exception:metrics={'parse_error':p.stdout.decode(errors='replace')}
    row={'candidate':name,'sample_rate':rate,'initial_block':block,'initial_factor_index':factor,'input_sha256':ih,'returncode':p.returncode,**metrics};rows.append(row)
    if p.returncode or metrics.get('unequal',1)!=0 or not metrics.get('finite',False):
     failures.append({'stage':name,'row':row,'stderr':p.stderr.decode(errors='replace')})

ui=[];current=ROOT/'mpc-skin/plugins/Fatstack'
for subtree in ['skins','Content']:
 for path in sorted((current/subtree).rglob('*')):
  if path.is_file():
   rel=path.relative_to(current);old=RELEASE/rel
   a=digest(path);b=digest(old) if old.exists() else None
   ui.append({'path':str(rel),'current':a,'released':b,'exact':a==b})
path=current/'plugin.json';ui.append({'path':'plugin.json','current':digest(path),'released':digest(RELEASE/'plugin.json'),'exact':sha256(path)==sha256(RELEASE/'plugin.json')})
for row in ui:
 if not row['exact']:failures.append({'ui_resource_changed':row})

summary={'source_default_candidates':len(names),'wheel_default_candidates':len(libraries)-len(names),
 'actual_default_comparisons':len(rows),'compared_float_words':sum(r.get('words',0)for r in rows),
 'unequal_float_words':sum(r.get('unequal',0)for r in rows),
 'all_outputs_finite':all(r.get('finite',False)for r in rows),'ui_resource_files':len(ui),
 'ui_resource_differences':sum(not r['exact']for r in ui),'schema_constructor_exact_candidates':sum(v['schema_constructor_release_exact']for v in lineage.values()),
 'parameter_ids':expected_ids,'failure_count':len(failures)}
write_json(HERE/'commands.json',commands);write_json(HERE/'hashes.json',hashes);write_json(HERE/'failures.json',failures)
result={'worker_id':'085','question':'Test compiled-out/default preservation and UI/schema lineage after final selected changes',
 'kind':'binary_regression_and_source_lineage_audit','status':'passed_bounded_native' if not failures else 'failed',
 'method':'Reuse actual compiled final defaults and installed-wheel-built defaults. Direct released-versus-default ABI contracts compare complete original stereo words with nonfinite input, startup, automation, rate/block changes, chunk reload and tail. Fresh compiler preprocessing checks recorded default flags remove experiment calls. Full constructor/schema and 67 package asset hashes are compared to retained release.',
 'scalar_metrics':summary,'lineage':lineage,'package_binary_receipt_checks':package_hash_receipts,
 'cases':rows,'ui_schema_hashes':ui,'commands':'commands.json','source_binary_input_shared_dependency_hashes':'hashes.json',
 'full_failures':failures,'conclusion':'See scalar metrics. This proves bounded compiled default preservation and source schema/resource lineage; it does not promote enabled adaptation.',
 'limitations':['Native Apple ARM64, two initial sample rates, two initial callback sizes; no timing, hardware, listening or universal equality claim.',
 'Recorded build commands/binary identities plus fresh preprocessing are checked; no redundant rebuild is performed.',
 'Actual ABI host enforces 17 parameters, 7 programs and 32-frame latency on every load. Stable parameter IDs/order/ranges are proved by exact constructor source, not a runtime ID introspection API.',
 'Private experiment stages contain source only: UI assets are production-versus-retained-release lineage, not separately staged candidate assets.',
 'FSAC-aware compiled-out state framing is intentionally different from release. Output equality does not imply identical saved chunk bytes.',
 'No final wheel-built default was available for guardband/permit045; their actual source-build defaults are tested. Four other wheel-built defaults are independently tested.',
 'This audit does not erase retained adaptive partition/fidelity failures or establish CPU savings.'],
 'runnable_artifact_path':str(HERE/'run.py'),'disposable_numeric_inputs':str(TMP)}
write_json(HERE/'result.json',result);print(json.dumps(summary))
