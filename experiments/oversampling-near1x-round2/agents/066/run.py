from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-066');B=Path('/private/tmp/fatstack-r2-059');O.mkdir(exist_ok=True)
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
inc=O/'dsp-lab/src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
header='''#pragma once
#include <algorithm>
#include <cstddef>
#include <cassert>
namespace dsp_lab { namespace runtime {
// Enumerate physical spans without changing logical order. No state/allocation.
// Preconditions: capacity>0, count<=capacity; nonthrowing callback preferred.
template<class Visit> void ring_spans(std::size_t capacity,std::size_t start,std::size_t count,Visit visit){
 assert(capacity && count<=capacity); start%=capacity;
 const auto first=std::min(count,capacity-start);
 if(first)visit(start,std::size_t(0),first);
 if(count>first)visit(std::size_t(0),first,count-first);
}
}}
'''
(inc/'runtime_ring_spans.hpp').write_text(header)
p=O/'src/LimiterIsland.h';s=p.read_text();t=s.replace('#include <array>','#include <array>\n#include <dsp_lab/runtime_ring_spans.hpp>')
needle='        for(int n=0;n<count;++n){auto& f=history[(cursor+std::uint64_t(n))&127];f.input[0]=left[n];f.input[1]=right[n];f.legacy[0]=legacyL[n];f.legacy[1]=legacyR[n];f.knee=knees[n];f.gain=gains[n];f.active=active;f.post=post;}'
replacement='''        // Keep the <=64-frame core boundary: earlier support must survive warm/render.
        dsp_lab::runtime::ring_spans(history.size(),cursor&127,std::size_t(count),
            [&](std::size_t dst,std::size_t src,std::size_t size){
                for(std::size_t j=0;j<size;++j){const auto n=src+j;auto& f=history[dst+j];
                    f.input[0]=left[n];f.input[1]=right[n];f.legacy[0]=legacyL[n];f.legacy[1]=legacyR[n];
                    f.knee=knees[n];f.gain=gains[n];f.active=active;f.post=post;}
            });'''
assert needle in t;t=t.replace(needle,replacement);p.write_text(t)
(H/'candidate.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(H/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_ring_spans.hpp')))
parent=json.load(open(R/'experiments/oversampling-near1x-round2/agents/059/result.json'));cmd=[v.replace(str(B)+'/src',str(O)+'/src').replace(str(B)+'/auto.dylib',str(O)+'/auto.dylib') for v in parent['commands'][0]];cmd.insert(1,'-I'+str(inc.parent));subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(workload,48000)
 for f in ['1x','2x','4x','8x']:
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=O/'auto.dylib'),x,48000,37,controls,f,True)
  z,base_trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=B/'auto.dylib'),x,48000,37,controls,f,True)
  rows.append(dict(workload=workload,factor=f,metrics=study.score(z,y,48000),input_hash=hashlib.sha256(x.tobytes()).hexdigest(),trace_exact=tr==base_trace,trace=tr))
res=dict(worker_id='066',question='Bound contiguous history writes at core-chunk and ring boundaries',kind='experiment',status='tested',method='Full actual059/041/043 CMSIS wrapper; preserve AoS Frame layout and 64-frame core boundaries, replace per-frame modulo with at most two contiguous span loops. Warm and render still occur per chunk. Distinct from060 final output copy and061 SoA storage. Whole unfitted stereo records.',commands=[cmd],candidate_path=str(O/'auto.dylib'),scalar_results={'cases':len(rows),'exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows),'unequal_words':sum(r['metrics']['unequal_float_words'] for r in rows),'trace_exact_cases':sum(r['trace_exact'] for r in rows)},cases=rows,hashes={n:sha256(O/'src'/n) for n in ['FatstackCore.h','LimiterIsland.h']},limits=['No CPU/cache-miss timing or hardware/listening claim. Storage footprint is not speed.','Generic write precondition count<=N; original capture count<=64 and ring capacity128. No allocation and no floating-point arithmetic in shared ring.','Native48k/37-frame finite cohort; full SDK lifecycle and other rates remain unqualified.','No cross-core-chunk capture deferral: would invalidate detector/replay support; compiler performance unmeasured.','Retains059 numerical proxy/overflow limitations and043 approximation/reference limitations.'])
res['hashes'].update(binary=sha256(O/'auto.dylib'),recipe=sha256(Path(__file__)),shared_header=sha256(inc/'runtime_ring_spans.hpp'))
write_json(H/'result.json',res);print(res['scalar_results'])
