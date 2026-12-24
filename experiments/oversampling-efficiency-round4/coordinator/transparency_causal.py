"""FIR-operator transparency guard: new policy experiment, not an audibility proof."""
from pathlib import Path
import sys,subprocess,shutil,json,datetime,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=Path('/private/tmp/fatstack-r4-planned-history');STAGE=Path('/private/tmp/fatstack-r4-transparency-causal');assert not STAGE.exists();STAGE.mkdir()
shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','*.egg-info','__pycache__'))
DSP=STAGE/'dsp-lab';inc=DSP/'src/dsp_lab/include/dsp_lab';shutil.copyfile(HERE/'runtime_lti_variation_guard.hpp',inc/'runtime_lti_variation_guard.hpp')
p=STAGE/'src/LimiterIsland.h';original=p.read_text();s=original.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_lti_variation_guard.hpp>')
s=s.replace('        double interpolationL1=1;','        double interpolationL1=1;\n        dsp_lab::runtime::LtiSecondDifferenceModel linearResponse;')
s=s.replace('            for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);','            linearResponse=dsp_lab::runtime::makeLtiSecondDifferenceModel(up32,down32,unsigned(f),32);\n            for(int c=0;c<2;++c){up[c].configure(up32,unsigned(f),64);')
s=s.replace('    dsp_lab::runtime::LivedUnsafeExtrema<double,float,81> livedExtrema;','    dsp_lab::runtime::LivedUnsafeExtrema<double,float,81> livedExtrema;\n    dsp_lab::runtime::VariationWindow<2,81> variationWindow;\n    static constexpr double relativeTransparencyBudget=2.5e-4,absoluteTransparencyBudget=2e-5;')
s=s.replace('        double peak=0;float knee=1;','        dsp_lab::runtime::VariationAccumulator<2> variation;\n        double peak=0;float knee=1;')
s=s.replace('            peak=std::max(peak,std::max(std::abs(f.input[0]),std::abs(f.input[1])));knee=std::min(knee,f.knee);}','            variation.push({double(float(f.input[0])),double(float(f.input[1]))});\n            peak=std::max(peak,std::max(std::abs(f.input[0]),std::abs(f.input[1])));knee=std::min(knee,f.knee);}')
s=s.replace('            peak=std::max(peak,std::max(std::abs(left[i]),std::abs(right[i])));knee=std::min(knee,knees[i]);}','            variation.push({double(float(left[i])),double(float(right[i]))});\n            peak=std::max(peak,std::max(std::abs(left[i]),std::abs(right[i])));knee=std::min(knee,knees[i]);}')
s=s.replace('        return peak*interpolationBound<double(knee)*.98;','        return peak*interpolationBound<double(knee)*.98&&paths[std::size_t(ceiling-1)].linearResponse.allows(variation.value(),relativeTransparencyBudget,absoluteTransparencyBudget);')
s=s.replace('        const bool linear=finite&&!extrema.forcedNegative','        const auto variation=variationWindow.push({double(float(left)),double(float(right))});\n        const bool transparent=paths[std::size_t(ceiling-1)].linearResponse.allows(variation,relativeTransparencyBudget,absoluteTransparencyBudget);\n        const bool linear=transparent&&finite&&!extrema.forcedNegative')
s=s.replace('livedExtrema.reset();certifiedFrames=0;','livedExtrema.reset();variationWindow.reset();certifiedFrames=0;')
s=s.replace('const int j=done+i;const double peak=std::max','const int j=done+i;(void)variationWindow.push({double(float(left[j])),double(float(right[j]))});const double peak=std::max')
# Relative-to-peak predicates are not monotone under adding future samples.
# Keep this first corrected prototype wholly sample-causal: no span shortcut.
a=s.index('    bool permitsLinear(');b=s.index('    struct Observation',a)
s=s[:a]+'    bool permitsLinear(const double*,const double*,const float*,int){return false;} // Causal per-frame guard only.\n'+s[b:]
assert s!=original;p.write_text(s)
r=subprocess.run(['diff','-u','--label','a/src/LimiterIsland.h','--label','b/src/LimiterIsland.h',str(BASE/'src/LimiterIsland.h'),str(p)],capture_output=True,text=True);(HERE/'transparency-causal-wrapper.patch').write_text(r.stdout)
contract='''# Linear FIR-operator transparency guard (private experiment)

`makeLtiSecondDifferenceModel(upFloatCoefficients, downFloatCoefficients, factor, nativeDelay)` forms the real-arithmetic phase-zero equivalent FIR, subtracts the delayed identity, and returns absolute DC mass, first moment and the L1 norm of second-difference remainder coefficients. It adds a Float dot-product triangle allowance and cast/post-operation margin. Inputs are finite nonempty Float coefficients, factor>0, finite dimensions whose allocation/arithmetic fit size_t, and nativeDelay inside response support. Configuration allocates; run it outside audio. The model has no signal state. Invalid coefficient/configuration input throws; allocation failures propagate.

For residual coefficients a[k], x[k]=x[0]+k*dx[1]+sum((k-j+1)*d2x[j]) gives |error|≤|sum(a)|*peak+|sum(k*a)|*slope+sum_j|sum_{k>=j}a[k]*(k-j+1)|*curvature, plus the stated Float allowance. These model coefficients are Double calculations, not outward-rounded interval proofs. Model fields are caller-readonly after factory creation. Assumptions include declared phase-zero FIR chronology, a linear clipper interval and the existing scalar/NEON Float kernels; arbitrary vendor, gain/nonlinearity/state-handover errors are not proven away.

`VariationAccumulator<Channels>` scans a complete finite sequence, with first differences after the second point and second differences after the third; no allocation. `VariationWindow<Channels,Window>` owns rolling maxima and two prior frames, with a known-zero reset history and no allocation. Nonfinite observations invalidate for Window subsequent finite observations. Channels and Window are positive compile-time sizes. Both accept explicit Double samples; the Fatstack adapter casts pre-limiter values to Float then Double to represent the actual FIR inputs. Ownership is per instance; no concurrent mutation. No signal latency is added.

`model.allows(summary, relativeBudget, absoluteBudget)` requires errorBound≤absoluteBudget and≤relativeBudget*peak. These are engineering policy budgets in input-linear units, not approved hearing thresholds or a formal whole-plugin fidelity guarantee. The frozen Fatstack experiment uses relative2.5e-4 and absolute2e-5. It preserves the earlier limiter/knee certificate, fast safety upshift,250ms hold and512-frame fade. The first corrected prototype disables the certified-span shortcut. All observations, including pending lookahead, use their own chronological81-frame variation window, exceeding the65-frame equivalent FIR support. A relative-to-peak predicate cannot be pooled over future frames without additional proof.

The first corrected prototype disables the certified-span shortcut: relative-to-peak budgets are not monotone under pooled future samples. Every decision uses the chronological per-frame window. This may add CPU overhead; no saving is inferred.\n\nThis is intended to reject the retained below-knee Nyquist tail that the old limiter-only test mistakenly treated as transparent. It changes adaptive routing and must be compared with same-factor fixed output. It does not claim exact preservation of the old unsafe adaptive output, fidelity over1x, an accepted audibility cutoff, a complete high-rate oracle or CPU savings. Full controls/gain behavior, directed arithmetic proof and target execution remain separate gates.
'''
(DSP/'docs/proposals/lti-variation-guard.md').write_text(contract);(HERE/'transparency-causal-contract.md').write_text(contract)
(DSP/'docs/proposals/lti-variation-guard.md').write_text('# LTI finite-difference variation model (private proposal)\n\n`makeLtiSecondDifferenceModel(const std::vector<float>& up, const std::vector<float>& down, unsigned factor, std::size_t nativeDelay)` constructs the phase-zero cascade residual against delayed identity. Coefficients must be finite and nonempty; factor is positive, sizes must fit size_t and available memory, delay is inside computed response support. Configuration allocates and can throw for invalid arguments or allocation failure; do it outside real-time processing. The model fields are read-only to callers after construction.\n\n`LtiSecondDifferenceModel::errorBound(const VariationSummary&) const` evaluates nonnegative DC, first-difference, second-difference and Float triangle terms, in input linear amplitude units. `allows(summary, relativeBudget, absoluteBudget)` requires finite nonnegative summary/budgets and a bound below both absoluteBudget and relativeBudget*peak. Callers own their policy budgets and full-consumer acceptance. The formula follows the finite discrete Taylor expansion; Double coefficient arithmetic is not outward-rounded interval proof, and the Float allowance does not prove arbitrary vendor/state/nonlinear/gain code. No algorithmic signal delay.\n\n`VariationAccumulator<Channels>::push(std::array<double,Channels>)` owns previous samples and the maximum magnitudes/differences over a scanned finite sequence. The first two points initialize derivative context. Nonfinite input makes its summary invalid until reset. `value()` returns the summary; reset clears context. No allocation.\n\n`VariationWindow<Channels,Window>::push(...)` owns three fixed-size rolling maxima and two previous frames per channel. Both template dimensions are positive. Reset means known zero prehistory. Nonfinite input resets maxima and invalidates the next Window finite observations. Ownership is per instance with no concurrent mutation; no allocation, exceptions or signal latency in push/reset.\n\nConsumers must provide every observation in chronological order, including any externally certified spans, and sufficient older support for their complete FIR before using bounds. Cast/interpolation/gain/nonlinearity/latency and arithmetic policy remain explicit consumer responsibilities. This is an experimental numerical mechanism, not a hearing threshold, generic vendor equivalence certificate or CPU claim. Runnable bounded model and negative-control example: examples/runtime_lti_variation_guard.cpp.\n')
with (DSP/'docs/RUNTIME_DSP.md').open('a') as guide:guide.write('\n\n## Private numerical proposals\n\nThe optional LTI variation guard and exact-plan signal-history copy are private, unpublished research extensions. See [the variation API contract](proposals/lti-variation-guard.md), [the history API contract](proposals/planned-history.md) and their runnable examples. Callers supply comparison budgets and retain complete-consumer, compiler, state and target validation. No production defaults or public release guarantees are implied.\n')
example='''#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include <cassert>
#include <cmath>
int main(){using namespace dsp_lab::runtime;
auto m=makeLtiSecondDifferenceModel({.25f,.5f,.25f},{1.f},1,1);VariationWindow<1,81>w;
for(int i=0;i<100;++i)w.push({.01});assert(m.allows(w.push({.01}),2.5e-4,2e-5));
for(int i=0;i<100;++i)w.push({i%2?1.:-1.});assert(!m.allows(w.push({1.}),2.5e-4,2e-5));
unsigned state=2404;int negatives=0;for(int i=0;i<8192;++i){VariationAccumulator<1>a;double x[3];for(auto&v:x){state=1664525*state+1013904223;v=(int(state>>16)-32768)/32768.;a.push({v});}const double actual=std::abs(.25*x[0]-.5*x[1]+.25*x[2]);assert(actual<=m.errorBound(a.value()));auto omitted=a.value();omitted.curvature=0;if(actual>m.errorBound(omitted))++negatives;}assert(negatives>8000);
auto dc=makeLtiSecondDifferenceModel({.5f},{1.f},1,0);assert(!dc.allows({.01,0,0,true},2.5e-4,2e-5));
w.push({INFINITY});for(int i=0;i<80;++i)assert(!w.push({.01}).finite);assert(w.push({.01}).finite);
}
'''
(DSP/'examples/runtime_lti_variation_guard.cpp').write_text(example);(HERE/'transparency-causal-example.cpp').write_text(example)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'causality_amendment':'V1 stopped after static review: pooled span peak can loosen a relative budget when future samples are added. V2 disables certified-span shortcut; every decision uses chronological per-frame window. Old partial source/results retained.', 'objective':'New route policy guards linear resampler transparency, including known8k tail. Preserve selected1x and fixed controls; evaluate adaptive against matching fixed, not exact old unsafe route.','parent':str(BASE),'source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},'engineering_budgets':{'relative':2.5e-4,'absolute_prelimiter':2e-5},'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'profiles':['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'],'factors':['1x','2x','4x','8x'],'policies':['off','sdkdefault'],'variants':['adaptive','fixed'],'events':True,'old_tail_regression':{'input':'/private/tmp/fatstack-r3-076/8000-color_controls.npy','rate':8000,'blocks':[1,37,128,511],'factors':[1,2,4,8],'events':True,'host':'/private/tmp/fatstack-r3-097/host'},'gates':'Existing unchanged study.score screen, not an approved hearing cutoff. Fixed/1x exact words and all failures retained. No fresh holdout output in this script.'};write_json(HERE/'transparency-causal-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'transparency-causal-plan.json'),'commands':[],'cases':[],'tail_cases':[]}
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});write_json(HERE/'results/transparency-causal.json',result);assert p.returncode==0,p.stderr
try:
 old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())
 for variant in plan['variants']:
  for policy in plan['policies']:
   cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]=='/private/tmp/fatstack-r3-post-balanced/'+variant+'.dylib');cmd=[v.replace('/private/tmp/fatstack-r3-post-balanced',str(STAGE))for v in cmd];cmd[cmd.index('-o')+1]=str(STAGE/(variant+'-'+policy+'.dylib'))
   if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
   run(cmd)
 for policy in plan['policies']:
  cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),*(['-ffp-contract=off','-fno-fast-math']if policy=='off'else[]),str(DSP/'examples/runtime_lti_variation_guard.cpp'),'-o',str(STAGE/('example-'+policy))];run(cmd);run([str(STAGE/('example-'+policy))])
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for variant in plan['variants']:
  for policy in plan['policies']:
   for rate in plan['rates']:
    for profile in plan['profiles']:
     x,controls=recipe.workload('busy_transients'if profile=='mono_hot'else profile,rate)
     if profile=='mono_hot':x[:,1]=x[:,0]
     for block in plan['blocks']:
      for factor in plan['factors']:
       ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'),x,rate,block,controls,factor,True)
       y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=STAGE/(variant+'-'+policy+'.dylib')),x,rate,block,controls,factor,True)
       result['cases'].append({'variant':variant,'policy':policy,'rate':rate,'profile':profile,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{'fixed_control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()},'score':study.score(ref,y,rate),'trace':trace})
     write_json(HERE/'results/transparency-causal.json',result)
    print(variant,policy,rate,len(result['cases']),flush=True)
 from dsp_lab.hosts import render_float32
 from dsp_lab.workspace import audio_workspace
 x=np.load(plan['old_tail_regression']['input'])
 with audio_workspace()as work:
  for policy in plan['policies']:
   for block in plan['blocks']:
    for factor in plan['old_tail_regression']['factors']:
     common=['8000',str(block),str(int(np.log2(factor))),'1',str(len(x)),str(work/'trace.json'),'0'];ref=render_float32([plan['old_tail_regression']['host'],str(Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'),*common],x);y=render_float32([plan['old_tail_regression']['host'],str(STAGE/('adaptive-'+policy+'.dylib')),*common],x)
     result['tail_cases'].append({'policy':policy,'block':block,'factor':factor,'metrics':study.score(ref,y,8000),'hashes':{'control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()}})
 result['status']='complete';result['summary']={variant:{'cases':sum(c['variant']==variant for c in result['cases']),'exact':sum(c['variant']==variant and c['score']['unequal_float_words']==0 for c in result['cases']),'screen_pass':sum(c['variant']==variant and c['score']['screen_pass']for c in result['cases'])}for variant in plan['variants']};result['summary']['tail']={'cases':len(result['tail_cases']),'screen_pass':sum(c['metrics']['screen_pass']for c in result['tail_cases'])};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(HERE/'results/transparency-causal.json',result)
print(result.get('summary'),flush=True)
