"""Fatstack integration of private DSP Lab vector Hermite clipping proposal."""
import difflib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
OUT=Path('/private/tmp/fatstack-r3-vector-hermite');BASE=Path('/private/tmp/fatstack-r3-002');SHARED=Path('/private/tmp/fatstack-r3-001/dsp-lab');REPORT=HERE/'results/vector-hermite.json'
if REPORT.exists():raise SystemExit('Fresh report required')
write_json(HERE/'vector-hermite-plan.json',{'kind':'new approximation and vector evaluation experiment','objective':'Reduce rational vector division cost using four AoS cubic-Hermite table loads/transposes and explicit Float FMA Horner. Preserve parent whole-record engineering gates, no global fast math or DSP topology changes.','shared_contract':'HermiteTanhBlock<Cells=512> constant-knee in-place block with scalar fallback; docs/contracts and shared source patch retained.','reference':'guard-fixed current uniform parent002, same selected factor; quality-over1x and CPU remain separate gates.','prior_limit':'Old003/038 approximations not SIMD AoS gather/Horner. This intentionally changes constant-knee evaluator arithmetic; ramps keep original scalar LUT.','limits':'Native contracts not universal proof; no CPU/MPC/listening claim. All worker builds still active.'})
commands=[]
try:
 shutil.copytree(SHARED,OUT/'dsp-lab',dirs_exist_ok=True);shutil.copytree(BASE/'src',OUT/'src')
 doc=OUT/'dsp-lab/docs/RUNTIME_DSP.md';old_doc=doc.read_text();doc.write_text(old_doc+'\n## Vector cubic-Hermite clipping proposal\n\nSee [HermiteTanhBlock API](api/hermite_tanh_block.md) for the private table/evaluation policy, memory, ownership, latency, contracts and limits. This is an optional approximation, not a production replacement.\n')
 patch=[]
 for rel in ['src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp','tests/cpp/hermite.cpp','docs/api/hermite_tanh_block.md','docs/RUNTIME_DSP.md']:
  old=(SHARED/rel).read_text()if(SHARED/rel).exists()else'';new=(OUT/'dsp-lab'/rel).read_text();patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel if old else'/dev/null',tofile='b/'+rel))
 (HERE/'vector-hermite-dsp-lab.patch').write_text(''.join(patch))
 header=OUT/'src/LimiterIsland.h';old=header.read_text();s=old.replace('#include <dsp_lab/runtime_softclip_block.hpp>','#include <dsp_lab/runtime_softclip_block.hpp>\n#include <dsp_lab/runtime_hermite_tanh_block.hpp>\ninline const dsp_lab::runtime::HermiteTanhBlock<512> fatstackHermiteBlock;').replace('dsp_lab::runtime::softClipReducedBlockPolicy<true>(hi.data(),std::size_t(count*factor),firstKnee);','fatstackHermiteBlock.softClip(hi.data(),std::size_t(count*factor),firstKnee);');assert s!=old;header.write_text(s);(HERE/'vector-hermite-wrapper.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/uniform/LimiterIsland.h',tofile='b/vector-hermite/LimiterIsland.h')))
 parent=json.loads((ROOT/'experiments/oversampling-fidelity-round3/agents/002/builds.json').read_text());libraries={}
 for original in parent['commands']:
  cmd=[v.replace(str(BASE)+'/src/',str(OUT)+'/src/')for v in original if not(v.startswith('-I/private/tmp/')and'/dsp-lab/'in v)and not(v.startswith('-I')and'/site-packages/dsp_lab/include'in v)]
  cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));target=OUT/Path(cmd[cmd.index('-o')+1]).name;cmd[cmd.index('-o')+1]=str(target);commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);libraries[target.stem]=str(target)
 # Retained actual SDK tests, changing only source include/dependency root.
 old=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/results/uniform-clip-quality.json').read_text());original=next(c for c in old['commands']if any(v.endswith('/sdk-test.cpp')for v in c));source=Path('/private/tmp/fatstack-r2-uniform-clip/sdk-test.cpp');test=OUT/'sdk-test.cpp';test.write_text(source.read_text().replace('/private/tmp/fatstack-r2-uniform-clip/',str(OUT)+'/'));cmd=[]
 for v in original:
  if v.startswith('-I/private/tmp/')and'/dsp-lab/'in v:continue
  if v.startswith('-I')and'/site-packages/dsp_lab/include'in v:continue
  cmd.append(v.replace('/private/tmp/fatstack-r2-uniform-clip/',str(OUT)+'/'))
 cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);t=subprocess.run([cmd[cmd.index('-o')+1]],check=True,capture_output=True,text=True)
 contracts=[]
 for sanitized in [False,True]:
  cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(OUT/'dsp-lab/src/dsp_lab/include'),str(OUT/'dsp-lab/tests/cpp/hermite.cpp'),'-o',str(OUT/('contract-sanitized'if sanitized else'contract-normal'))]
  if sanitized:cmd.insert(1,'-fsanitize=address,undefined')
  commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);run=subprocess.run([cmd[-1]],check=True,capture_output=True,text=True);contracts.append({'sanitized':sanitized,'stdout':run.stdout,'stderr':run.stderr,'binary_sha256':sha256(Path(cmd[-1]))})
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('prior_fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 rows=[]
 for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  for events in [False,True]:
   for rate,block in [(48000,128),(96000,37)]:
    x,controls=recipe.workload(name,rate)
    for factor in ['1x','2x','4x','8x']:
     args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'adaptive.dylib');ref,_=study.render(args,x,rate,block,controls,factor,events)
     args.plugin=OUT/'adaptive.dylib';y,trace=study.render(args,x,rate,block,controls,factor,events);rows.append({'workload':name,'rate':rate,'block':block,'factor':factor,'events':events,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'metrics':study.score(ref,y,rate),'trace':trace})
 write_json(REPORT,{'status':'complete','libraries':libraries,'commands':commands,'shared_contracts':contracts,'sdk_test':{'stdout':t.stdout,'stderr':t.stderr},'cases':rows,'summary':{'pass':sum(r['metrics']['screen_pass']for r in rows),'total':len(rows)},'hashes':{'recipe':sha256(Path(__file__)),'wrapper':sha256(header),'shared_header':sha256(OUT/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp'),'shared_patch':sha256(HERE/'vector-hermite-dsp-lab.patch')},'limits':['Intentional native approximation change, bounded sampled/whole-record evidence only.','No CPU, MPC or listening claim.','Existing core block scheduling and oldfilter/reference limits remain.','Full shared suite/wheel validation is separate from these C++ tests.']})
 print('Vector Hermite',sum(r['metrics']['screen_pass']for r in rows),'/',len(rows),'SDK',t.stdout.strip(),'contracts',contracts)
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','exception':str(exc),'stderr':stderr,'commands':commands});raise
