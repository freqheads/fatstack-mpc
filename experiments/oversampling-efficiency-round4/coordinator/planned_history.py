"""Fatstack composition of exact configuration identity and full live-history copying."""
from pathlib import Path
import shutil,json,subprocess,sys,datetime,hashlib
from dsp_lab.provenance import sha256,write_json
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/fatstack-r4-compact-sink');STAGE=Path('/private/tmp/fatstack-r4-planned-history');assert not STAGE.exists();STAGE.mkdir()
shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__','*.egg-info'))
DSP=STAGE/'dsp-lab';INC=DSP/'src/dsp_lab/include/dsp_lab'
# Interned exact identities from008; unlike019 this does no dirty-word scan.
header='runtime_cmsis_fir_f32.hpp';shutil.copyfile(Path('/private/tmp/fatstack-r4-008/dsp-lab/src/dsp_lab/include/dsp_lab')/header,INC/header)
p=INC/header;s=p.read_text();anchor='    bool copySignalStateFrom(const CmsisFirF32& other) noexcept {';assert anchor in s
s=s.replace(anchor,'''    bool signalPlanCompatibleWith(const CmsisFirF32& other) const noexcept {
        return plan_ && plan_.get()==other.plan_.get();
    }
    bool copySignalHistoryFrom(const CmsisFirF32& other) noexcept {
#if defined(ARM_MATH_MVEF)
        return copySignalStateFrom(other); // MVE prefix layout is not qualified.
#else
        if(!signalPlanCompatibleWith(other))return false;
        if(this==&other)return true;
        const auto taps=stride_==1?fir_.numTaps:decimator_.numTaps;
        if(!taps)return false;
        std::copy_n(other.state_.data(),std::size_t(taps-1),state_.data());
        return true;
#endif
    }
'''+anchor);p.write_text(s)
p=INC/'runtime_fir_f32.hpp';s=p.read_text();anchor='    bool copySignalStateFrom(const PolyphaseFirF32& other) noexcept {';assert anchor in s
s=s.replace(anchor,'''    // Available when the selected Kernel implements these explicit contracts.
    bool signalPlanCompatibleWith(const PolyphaseFirF32& other) const noexcept {
        if(maximum_!=other.maximum_ || phases_.empty() || phases_.size()!=other.phases_.size())return false;
        for(std::size_t i=0;i<phases_.size();++i)if(!phases_[i].signalPlanCompatibleWith(other.phases_[i]))return false;
        return true;
    }
    bool copySignalHistoryFrom(const PolyphaseFirF32& other) noexcept {
        if(!signalPlanCompatibleWith(other))return false;
        for(std::size_t i=0;i<phases_.size();++i)if(!phases_[i].copySignalHistoryFrom(other.phases_[i]))return false;
        return true;
    }
'''+anchor);p.write_text(s)
p=STAGE/'src/LimiterIsland.h';s=p.read_text();anchor='bool copied=up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]);';assert anchor in s;s=s.replace(anchor,'bool copied=up[1].signalPlanCompatibleWith(up[0])&&down[1].signalPlanCompatibleWith(down[0])&&up[1].copySignalHistoryFrom(up[0])&&down[1].copySignalHistoryFrom(down[0]);');p.write_text(s)
contract='''# Exact-plan contiguous signal-history copy (private proposal)

`CmsisFirF32::signalPlanCompatibleWith(other) const noexcept` compares live configure-time exact-interned identities. Worker008's immutable plan rules, failed-configuration invalidation, configure-time registry/allocations and unconfigured fail-closed contract remain. No coefficients are scanned and no lock/allocation occurs in these audio calls.

`copySignalHistoryFrom(other) noexcept` returns false without copying for incompatible or unconfigured kernels. For the qualified native scalar/NEON CMSIS layout it copies exactly `numTaps-1` Float words from the persistent history prefix, preserving all bits and source order; scratch is not copied or compared. Input/output sample processing, coefficients, latency, reset and signal histories remain unchanged. MVE uses the original complete-state copy instead because its alternate prefix layout is not qualified. Concurrent mutation/processing of either object is forbidden; caller owns lifecycle and setup success.

Polyphase's same-named methods first validate every phase, then copy histories. They require a Kernel implementing these explicit methods and otherwise instantiate no new requirement on other kernel users. Self-copy is supported. Phases retain independent state; no stereo summing or arithmetic regrouping. Scratch is rewritten by each kernel before it is read by subsequent calls under the declared CMSIS implementation/version; this is not a promise for arbitrary future vendor backends.

Example: prepare equal left/right FIR or Polyphase plans; after a channel's identical input history has been proven from reset, require right.signalPlanCompatibleWith(left) and right.copySignalHistoryFrom(left) before skipping right's duplicate processing. The Fatstack adapter validates both up/down plans before copies, and invalidates mono sharing permanently on divergent Float input words, including signed zero.

This differs from worker019's dirty-run proposal: it copies the entire live prefix contiguously, with no per-word scan or diagnostic counters. It also composes worker008's identity to avoid runtime coefficient comparisons. Source evidence for the retained actual native CMSIS object prefix is archived in agent019/SOURCE-PROOF.json. Complete native consumer qualification follows a separately frozen plan. ARM execution, allocation-fault paths, future vendor layouts, CPU savings, fidelity over1x and listening remain separate gates.
'''
(DSP/'docs/proposals').mkdir(parents=True,exist_ok=True);(DSP/'docs/proposals/planned-history.md').write_text(contract);(HERE/'planned-history-contract.md').write_text(contract)
# Preserve contracts for the integrated preexisting proposal headers in the actual tree.
for worker,name in [('004','planar-output-view.md'),('006','lived-unsafe-extrema.md'),('008','configure-token.md')]:
 src=Path('/private/tmp/fatstack-r4-'+worker+'/dsp-lab/docs/proposals')/name
 if src.exists():shutil.copyfile(src,DSP/'docs/proposals'/name)
(DSP/'examples').mkdir(exist_ok=True)
(DSP/'examples/runtime_planned_history.cpp').write_text('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\n#include <array>\n#include <cassert>\n#include <cstring>\nint main(){\n using K=dsp_lab::runtime::CmsisFirF32;\n K a,b,bad,empty;const std::vector<float> taps{.01f,.02f,.03f,.04f,.8f,.04f,.03f,.02f,.01f};\n a.configure(taps,64,2);b.configure(taps,64,2);auto altered=taps;altered[1]=-.02f;bad.configure(altered,64,2);\n std::array<float,64>x{},z{},o{},p{};for(int i=0;i<64;++i){x[i]=(i%7-3)*.125f;z[i]=.31f;}\n assert(a.process(x.data(),o.data(),64));assert(b.process(z.data(),p.data(),64));\n assert(!empty.copySignalHistoryFrom(empty));assert(!b.copySignalHistoryFrom(bad));assert(b.copySignalHistoryFrom(a));assert(a.copySignalHistoryFrom(a));\n assert(a.process(x.data(),o.data(),64));assert(b.process(x.data(),p.data(),64));assert(std::memcmp(o.data(),p.data(),32*sizeof(float))==0);\n using P=dsp_lab::runtime::PolyphaseFirF32<K>;P l,r;l.configure(taps,2,32);r.configure(taps,2,32);\n assert(l.process(x.data(),o.data(),32));assert(r.process(z.data(),p.data(),32));assert(r.signalPlanCompatibleWith(l));assert(r.copySignalHistoryFrom(l));\n assert(l.process(x.data(),o.data(),32));assert(r.process(x.data(),p.data(),32));assert(std::memcmp(o.data(),p.data(),64*sizeof(float))==0);\n}\n')
(HERE/'planned-history-example.cpp').write_text('#include <dsp_lab/runtime_cmsis_fir_f32.hpp>\n#include <array>\n#include <cassert>\n#include <cstring>\nint main(){\n using K=dsp_lab::runtime::CmsisFirF32;\n K a,b,bad,empty;const std::vector<float> taps{.01f,.02f,.03f,.04f,.8f,.04f,.03f,.02f,.01f};\n a.configure(taps,64,2);b.configure(taps,64,2);auto altered=taps;altered[1]=-.02f;bad.configure(altered,64,2);\n std::array<float,64>x{},z{},o{},p{};for(int i=0;i<64;++i){x[i]=(i%7-3)*.125f;z[i]=.31f;}\n assert(a.process(x.data(),o.data(),64));assert(b.process(z.data(),p.data(),64));\n assert(!empty.copySignalHistoryFrom(empty));assert(!b.copySignalHistoryFrom(bad));assert(b.copySignalHistoryFrom(a));assert(a.copySignalHistoryFrom(a));\n assert(a.process(x.data(),o.data(),64));assert(b.process(x.data(),p.data(),64));assert(std::memcmp(o.data(),p.data(),32*sizeof(float))==0);\n using P=dsp_lab::runtime::PolyphaseFirF32<K>;P l,r;l.configure(taps,2,32);r.configure(taps,2,32);\n assert(l.process(x.data(),o.data(),32));assert(r.process(z.data(),p.data(),32));assert(r.signalPlanCompatibleWith(l));assert(r.copySignalHistoryFrom(l));\n assert(l.process(x.data(),o.data(),32));assert(r.process(x.data(),p.data(),32));assert(std::memcmp(o.data(),p.data(),64*sizeof(float))==0);\n}\n')
for kind,files,parent in [('dsp-lab',['runtime_cmsis_fir_f32.hpp','runtime_fir_f32.hpp'],BASE/'dsp-lab/src/dsp_lab/include/dsp_lab'),('wrapper',['LimiterIsland.h'],BASE/'src')]:
 patch=''
 for name in files:
  dest=(INC if kind=='dsp-lab'else STAGE/'src')/name
  label=('src/dsp_lab/include/dsp_lab/'if kind=='dsp-lab'else'src/')+name
  r=subprocess.run(['diff','-u','--label','a/'+label,'--label','b/'+label,str(parent/name),str(dest)],capture_output=True,text=True);patch+=r.stdout
 (HERE/('planned-history-'+kind+'.patch')).write_text(patch)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Preserve whole outputs under full pipeline, including mono/divergent stereo; no CPU inference from bytes avoided.','parent':str(BASE),'source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'profiles':['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'],'factors':['1x','2x','4x','8x'],'policies':['off','sdkdefault'],'variants':['adaptive','fixed'],'events':True,'vendor_layout':'Actual retained native NEON object source documented by019; no ARM execution claim.'};write_json(HERE/'planned-history-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'planned-history-plan.json'),'commands':[],'cases':[]};write_json(HERE/'results/planned-history.json',result)
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())
for variant in plan['variants']:
 for policy in plan['policies']:
  cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]=='/private/tmp/fatstack-r3-post-balanced/'+variant+'.dylib');cmd=[v.replace('/private/tmp/fatstack-r3-post-balanced',str(STAGE))for v in cmd];cmd[cmd.index('-o')+1]=str(STAGE/(variant+'-'+policy+'.dylib'))
  if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
  p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});write_json(HERE/'results/planned-history.json',result);assert p.returncode==0,p.stderr
# Compile the runnable shared example against the SAME actual vendor objects.
for policy in plan['policies']:
 template=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]=='/private/tmp/fatstack-r3-post-balanced/adaptive.dylib')
 flags=[v.replace('/private/tmp/fatstack-r3-post-balanced',str(STAGE))for v in template if v.startswith('-I') or v.startswith('-D') or v.endswith('.o')]
 cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',*(['-ffp-contract=off','-fno-fast-math']if policy=='off'else[]),*flags,str(DSP/'examples/runtime_planned_history.cpp'),'-o',str(STAGE/('example-'+policy))]
 for operation in [cmd,[str(STAGE/('example-'+policy))]]:
  p=subprocess.run(operation,capture_output=True,text=True);result['commands'].append({'argv':operation,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});write_json(HERE/'results/planned-history.json',result);assert p.returncode==0,p.stderr
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
try:
 for variant in plan['variants']:
  for policy in plan['policies']:
   for rate in plan['rates']:
    for profile in plan['profiles']:
     x,controls=recipe.workload('busy_transients'if profile=='mono_hot'else profile,rate)
     if profile=='mono_hot':x[:,1]=x[:,0]
     for block in plan['blocks']:
      for factor in plan['factors']:
       ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r4-001')/policy/(variant+'.dylib')),x,rate,block,controls,factor,True)
       y,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=STAGE/(variant+'-'+policy+'.dylib')),x,rate,block,controls,factor,True)
       result['cases'].append({'variant':variant,'policy':policy,'rate':rate,'profile':profile,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{'control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()},'score':study.score(ref,y,rate)})
     write_json(HERE/'results/planned-history.json',result)
    print(variant,policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={variant:{'cases':sum(c['variant']==variant for c in result['cases']),'exact':sum(c['variant']==variant and c['score']['unequal_float_words']==0 for c in result['cases'])}for variant in plan['variants']};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(HERE/'results/planned-history.json',result)
print(result.get('summary'),flush=True)
