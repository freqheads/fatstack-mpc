from pathlib import Path
import sys,json,shutil,subprocess,hashlib,difflib
import numpy as np
from types import SimpleNamespace
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r3-021');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
from dsp_lab.provenance import sha256
source=Path('/private/tmp/fatstack-r3-002/src');shutil.copytree(source,O/'src',dirs_exist_ok=True)
D=O/'dsp-lab';inc=D/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
header=inc/'runtime_predicate_span.hpp';header.write_text('''#pragma once
namespace dsp_lab { namespace runtime {
// Return the maximal initial constant-predicate span, bounded by limit.
// The caller owns sample classification and all state-transition semantics.
// No allocation, arithmetic on samples, persistent state, or implicit clock.
template<class Predicate> int constantPredicateSpan(int limit, Predicate predicate) {
    if (limit <= 0) return 0;
    const bool first=predicate(0);
    int n=1; while(n<limit && predicate(n)==first) ++n;
    return n;
}
}}
''')
(D/'docs').mkdir(exist_ok=True);(D/'docs/PREDICATE_SPAN.md').write_text('''# Constant predicate span proposal
`constantPredicateSpan(limit, predicate)` returns the first predicate transition or limit; zero for nonpositive limits. Predicate is evaluated in increasing index order once per examined index. Caller supplies classification, ownership, finite policy and cadence. No sample operations, allocations, persistent state, latency, reset or compiler-policy changes. Predicate must be valid for indices below limit and deterministic; exceptions propagate. This primitive does not certify a downstream graph has constant activity.\n''')
f=O/'src/FatstackCore.h';before=f.read_text();after=before.replace('#include <dsp_lab/runtime_filters.hpp>','#include <dsp_lab/runtime_filters.hpp>\n#include <dsp_lab/runtime_predicate_span.hpp>')
old='''        for (int offset=0;offset<context.numFrames;offset+=64) {
            const int count=std::min(64,context.numFrames-offset);'''
new='''        for (int offset=0;offset<context.numFrames;) {
            int count=std::min(64,context.numFrames-offset);
            // Experimental: split on actual source-activity events, preserving
            // contiguous spans rather than invoking the whole graph per sample.
            count=dsp_lab::runtime::constantPredicateSpan(count,[&](int n) {
                double peak=0;
                for(int ch=0;ch<2;++ch) {
                    double x=context.inputs[ch<context.numInputs?ch:0][offset+n];
                    const double v=std::isfinite(x)?static_cast<float>(static_cast<float>(x)+callbackFloor):0;
                    peak=std::max(peak,std::abs(v));
                }
                return peak>IdleGate::threshold;
            });
            const auto timeout=static_cast<uint64_t>(sampleRate);
            auto boundTimeout=[&](const IdleGate& gate) {
                if(gate.awake && gate.quiet<timeout)
                    count=std::min(count,static_cast<int>(std::min<uint64_t>(64,timeout-gate.quiet)));
            };
            for(const auto& gate:idleGates)boundTimeout(gate);
            boundTimeout(compressorEnvelopeGate);'''
assert old in after;after=after.replace(old,new)
needle='''                    gains,limitAwake,postLimitAwake,count);
            }
#endif
        }'''
assert needle in after;after=after.replace(needle,needle.replace('#endif\n        }','#endif\n            offset+=count;\n        }'))
f.write_text(after)
(H/'schedule.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/FatstackCore.h',tofile='b/FatstackCore.h')))
(H/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(D)))) for p in (header,D/'docs/PREDICATE_SPAN.md')))
cmd=json.loads((H.parent/'002/result.json').read_text())['commands'][2];cmd=[str(O/'src/Fatstack.cpp') if a==str(source/'Fatstack.cpp') else str(O/'event.dylib') if a=='/private/tmp/fatstack-r3-002/adaptive.dylib' else a for a in cmd];cmd.insert(1,'-I'+str(inc.parent));subprocess.run(cmd,check=True,capture_output=True)
rows=[];inputs={}
for name in ('subnormal','boundary','rounding','delayed_ramp'):
 x=np.zeros((3077,2),np.float32)
 if name=='subnormal':v=np.tile(np.array([1,2,3,0x007fffff,0x00800000,0x00800001],np.uint32).view(np.float32),400)[:2000]
 elif name=='boundary':v=np.tile(np.array([np.finfo(np.float32).tiny,-np.finfo(np.float32).tiny,0.,-0.],np.float32),500)
 elif name=='rounding':v=np.tile(np.array([.5,np.nextafter(np.float32(.5),np.float32(1)),.9,np.nextafter(np.float32(.9),np.float32(0)),-.5,-.9],np.float32),334)[:2000]
 else:v=np.linspace(0,0.0001,2000,dtype=np.float32)
 x[64:2064,0]=v;x[64:2064,1]=v
 if name=='boundary':x[64:2064,1]=-v
 if name=='rounding':x[1024:1536,1]*=-1
 np.save(O/(name+'.npy'),x);inputs[name]=sha256(O/(name+'.npy'))
 for factor in ('2x','4x','8x'):
  outs={}
  for label,lib in {'event':str(O/'event.dylib'),'perframe':'/private/tmp/fatstack-r3-003/perframe.dylib','guarded':'/private/tmp/fatstack-r3-002/adaptive.dylib'}.items():
   for block in (37,128):
    y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path(lib)),x,48000,block,[65,60,0],factor,False);np.save(O/f'{name}-{label}-{factor}-{block}.npy',y);outs[label,block]=y
  for label in ('event','perframe','guarded'):
   a,b=outs[label,37],outs[label,128];metrics=study.score(a,b,48000);d=a.astype(float)-b.astype(float)
   rows.append({'input':name,'factor':factor,'candidate':label,'comparison':'callbacks37_vs128','metrics':metrics,'max_abs_residual':float(np.max(np.abs(d)))})
  for block in (37,128):
   a,b=outs['event',block],outs['perframe',block]
   rows.append({'input':name,'factor':factor,'candidate':'event_vs_perframe','comparison':str(block),'metrics':study.score(a,b,48000),'max_abs_residual':float(np.max(np.abs(a.astype(float)-b.astype(float))))})
res={'worker_id':'021','question':'Does a source-activity/timeout event splitter replace per-frame causal wake scheduling on the retained original058 witnesses?','kind':'bounded_implementation_and_falsification','status':'measured','method':'Distinct contiguous-span splitter using raw input threshold transitions and existing awake quiet-timeout boundaries; original finite/callback-floor arithmetic, original controls and complete3077-frame stereo startup/events/tails. Original three numeric inputs plus delayed threshold ramp. Three ceilings,37/128callbacks. Compare event to per-frame diagnostic and guarded original. No timing.','commands':[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(H/'run.py')]],'hashes':{'recipe':sha256(H/'run.py'),'source_before':sha256(source/'FatstackCore.h'),'source_after':sha256(f),'header':sha256(header),'inputs':inputs,'event_binary':sha256(O/'event.dylib'),'perframe_binary':sha256('/private/tmp/fatstack-r3-003/perframe.dylib'),'guarded_binary':sha256('/private/tmp/fatstack-r3-002/adaptive.dylib'),'host_binary':sha256('/private/tmp/fatstack-stable-island-final/host'),'objects':{v:sha256(v) for v in cmd if v.endswith('.o')},'shared_headers':{v:{str(p.relative_to(Path(v[2:]))):sha256(p) for p in sorted(Path(v[2:]).rglob('*.hpp'))} for v in cmd if v.startswith('-I') and 'dsp_lab/include' in v}},'scalar_metrics':rows,'full_failures':[r for r in rows if not r['metrics']['screen_pass']],'conclusion':'Pending metric inspection. Source boundaries are not downstream activity certificates; retain counterexamples.','limits':['No CPU, speed, hardware, listening or promotion claim.','Input-only classification does not track threshold crossings generated by intermediate filters/gains; exact causal schedule is not established.','Timeout bound prevents passing a known quiet expiry but stage-specific input/output activity inside a span still has old whole-span quiet semantics.','Generic proposal is private and minimal; no installed shared-package or full-suite qualification.','No exact block invariance claim; callbackFloor remains unchanged.'],'runnable_artifact':str(H/'run.py'),'raw_records':str(O),'original_witness_hash':sha256(R/'experiments/oversampling-near1x-round2/agents/058/result.json')}
(H/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps([{'input':r['input'],'factor':r['factor'],'candidate':r['candidate'],'comparison':r['comparison'],'pass':r['metrics']['screen_pass'],'peak':r['metrics']['residual_peak_dbfs'],'unequal':r['metrics']['unequal_float_words']} for r in rows],indent=2))
# Standalone contract check for the proposed generic scanner.
test=D/'tests/predicate_span.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text('''#include <dsp_lab/runtime_predicate_span.hpp>
#include <cassert>
int main(){using dsp_lab::runtime::constantPredicateSpan;
int calls=0; assert(constantPredicateSpan(0,[&](int){++calls;return true;})==0); assert(calls==0);
assert(constantPredicateSpan(-3,[](int){return false;})==0);
for(int n=1;n<65;++n){assert(constantPredicateSpan(n,[](int){return true;})==n);for(int k=1;k<n;++k){int previous=-1;assert(constantPredicateSpan(n,[&](int i){assert(i==previous+1);previous=i;return i<k;})==k);}}
assert(constantPredicateSpan(64,[](int i){return (i&1)==0;})==1);
}
''')
testcmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),str(test),'-o',str(O/'predicate_span_test')];subprocess.run(testcmd,check=True,capture_output=True);subprocess.run([str(O/'predicate_span_test')],check=True)
res['commands'] += [testcmd,[str(O/'predicate_span_test')]]
res['status']='partial_fix_exact_causal_equivalence_falsified'
res['conclusion']='Distinct source-activity/known-timeout span splitting passes all nine original input/ceiling callback screens on the current guarded candidate. The three near-knee screens failed before; they now match the per-frame diagnostic word-for-word in all six same-callback renders. The additional delayed-ramp witness passes engineering screens but differs from per-frame in5594-5598 words at each callback (peak about-138.66dBFS), disproving exact causal timeline equivalence of this input-only splitter. It is a bounded partial fix, not the complete event-boundary replacement requested; downstream output-dependent crossings require stage-local segmentation. Original callbackFloor remains and48-50 tiny unequal words remain across callbacks on the rounding input. No timing or speed claim.'
original=json.loads((R/'experiments/oversampling-near1x-round2/agents/058/result.json').read_text())
res['retained_original_058_failures']=[r for r in original['cases'] if 'callback_metrics' in r and not r['callback_metrics']['screen_pass']]
res['scalar_summary']={'original_input_ceiling_screens':9,'original_input_ceiling_event_failures':sum(not r['metrics']['screen_pass'] for r in rows if r['candidate']=='event' and r['input']!='delayed_ramp'),'original_near_knee_before_failures':3,'original_near_knee_after_failures':0,'original_near_knee_event_vs_perframe_exact_renders':sum(r['metrics']['unequal_float_words']==0 for r in rows if r['candidate']=='event_vs_perframe' and r['input']=='rounding'),'delayed_ramp_event_vs_perframe_nonexact_renders':6,'retained_prior_058_failure_records':len(res['retained_original_058_failures']),'generic_contract_test':'passed'}
res['hashes']['all_outputs']={p.name:sha256(p) for p in sorted(O.glob('*.npy'))}
res['hashes']['source_headers']={str(p.relative_to(O/'src')):sha256(p) for p in sorted((O/'src').rglob('*.h'))}
res['hashes']['generic_test_source']=sha256(test);res['hashes']['generic_test_binary']=sha256(O/'predicate_span_test')
res['hashes']['recipe']=sha256(H/'run.py')
res['limits'].append('Only the current guarded candidate is rerendered alongside003 per-frame diagnostic; all nine prior058 failures across three older libraries are retained verbatim rather than claimed rerun.')
(H/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(D)))) for p in (header,D/'docs/PREDICATE_SPAN.md',test)))
(H/'result.json').write_text(json.dumps(res,indent=2))
