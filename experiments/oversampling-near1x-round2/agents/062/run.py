"""Private exact-expiry full CMSIS wrapper integration. No CPU clocks."""
from pathlib import Path
import json,shutil,subprocess,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r2-062'); BASE=Path('/private/tmp/fatstack-r2-knee-hoist')
OUT.mkdir(parents=True,exist_ok=True)
shared=OUT/'dsp-lab';shared.mkdir(exist_ok=True)
patch=HERE/'dsp-lab.patch'
if not (shared/'src/dsp_lab/include/dsp_lab/runtime_extrema.hpp').exists(): subprocess.run(['patch','-p1','--forward','-i',str(patch)],cwd=shared,check=True)
shutil.copytree(BASE/'src',OUT/'src',dirs_exist_ok=True)
h=OUT/'src/LimiterIsland.h';old=h.read_text();new=old.replace('#include <array>','#include <dsp_lab/runtime_extrema.hpp>\n#include <array>',1)
new=new.replace('    std::array<Frame,128> history{};','    std::array<Frame,128> history{};\n    dsp_lab::runtime::MonotonicExtremum<double,80> historyPeak;\n    dsp_lab::runtime::MonotonicExtremum<float,80,std::less_equal<float>> historyKnee;')
scan='        for(std::uint64_t back=1;back<=std::min<std::uint64_t>(80,cursor);++back){const auto& f=history[(cursor-back)&127];peak=std::max(peak,std::max(std::abs(f.input[0]),std::abs(f.input[1])));knee=std::min(knee,f.knee);}'
assert scan in new
new=new.replace(scan,'        peak=historyPeak.valueOr(0.);knee=std::min(1.f,historyKnee.valueOr(1.f));')
new=new.replace('void reset(int initial){history={};','void reset(int initial){historyPeak.reset();historyKnee.reset();history={};')
needle='f.active=active;f.post=post;}'
assert needle in new
new=new.replace(needle,'''f.active=active;f.post=post;
            // Certificate above consumed previous80 + complete current chunk first.
            // Maintain even at1x so subsequent oversampling selection sees exact history.
            const auto index=cursor+std::uint64_t(n),first=index>=79?index-79:0;
            historyPeak.expireBefore(first);historyKnee.expireBefore(first);
            historyPeak.push(index,std::max(std::abs(left[n]),std::abs(right[n])));
            historyKnee.push(index,knees[n]);}''')
h.write_text(new)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
prior=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/results/knee-hoist-quality.json').read_text())
commands=[]
for cmd in prior['commands']:
    cmd=[v.replace(str(BASE)+'/',str(OUT)+'/') for v in cmd]
    cmd[1:1]=['-I'+str(shared/'src/dsp_lab/include')]
    commands.append(cmd)
(OUT/'sdk-test.cpp').write_text((BASE/'sdk-test.cpp').read_text().replace(str(BASE)+'/src',str(OUT)+'/src'))
for cmd in commands: subprocess.run(cmd,check=True,capture_output=True)
sdk=subprocess.run([str(OUT/'test')],check=True,capture_output=True,text=True)
test=shared/'tests/runtime_extrema.cpp'
expirycmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(shared/'src/dsp_lab/include'),str(test),'-o',str(OUT/'expiry')]
subprocess.run(expirycmd,check=True,capture_output=True)
expiry=json.loads(subprocess.check_output([str(OUT/'expiry')],text=True))
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe002',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for block in (1,37,511):
 for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
  x,controls=recipe.workload(workload,48000)
  for factor in (('1x','2x','4x','8x') if block==37 else ('8x',)):
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib')
   ref,reftrace=study.render(args,x,48000,block,controls,factor,True)
   args.plugin=OUT/'auto.dylib';y,trace=study.render(args,x,48000,block,controls,factor,True)
   rows.append(dict(block=block,workload=workload,factor=factor,metrics=study.score(ref,y,48000),trace=trace,reference_trace=reftrace,input_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
   write_json(OUT/'partial.json',rows)
result=dict(worker_id='062',question='Integrate exact monotonic history extrema into current full CMSIS/F32/LUT/knee-hoist wrapper',kind='experiment',status='complete',method='Replace previous80 scan with private DSP Lab monotonic max/min; fold current chunk unchanged before inserting; keep queues current at1x; unchanged knees/gains/clipping/latency/state',commands=commands+[expirycmd,[str(OUT/'test')],[str(OUT/'expiry')]],recipe_command='/private/tmp/fatstack-1.3-release-venv/bin/python '+str(HERE/'run.py'),hashes={str(p):sha256(p) for p in (h,OUT/'auto.dylib',OUT/'test',OUT/'expiry',shared/'src/dsp_lab/include/dsp_lab/runtime_extrema.hpp',HERE/'run.py',BASE/'auto.dylib')},scalar_results=dict(expiry=expiry,sdk=json.loads(sdk.stdout),full_wrapper_cases=len(rows),exact_cases=sum(r['metrics']['unequal_float_words']==0 for r in rows),unequal_float_words=sum(r['metrics']['unequal_float_words'] for r in rows)),cases=rows,candidate=str(OUT/'auto.dylib'),source_stage=str(OUT/'src'),conclusion='Exact same-platform full-record comparison against current CMSIS knee-hoist parent; no CPU claim',limits=['Native Apple ARM64 macOS strict contraction-off, not actual MPC.','Finite-input monotonic API requires strictly increasing nonwrapping indices; no universal nonfinite/fenv claim.','Original selected ceiling/state/handover policies unchanged; existing quality/reference acceptance limitations remain.','No CPU timing, listening, hardware, production/pin/shared checkout changes.','Private API behavioral+sanitizer checks only; complete DSP Lab package suite deferred.'],failures=['Initial compile invocation was terminated by an overly short1s command timeout; complete rebuild and all tests then passed.'])
write_json(HERE/'result.json',result)
print(json.dumps(result['scalar_results']))
