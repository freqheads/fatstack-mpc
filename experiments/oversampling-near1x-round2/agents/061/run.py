from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-061');B=Path('/private/tmp/fatstack-r2-059');O.mkdir(exist_ok=True)
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
inc=O/'dsp-lab/src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
header='''#pragma once
#include <array>
#include <tuple>
#include <algorithm>
#include <cstddef>
namespace dsp_lab { namespace runtime {
// Fixed-capacity column store. No cursor ownership, allocation or arithmetic.
// Caller supplies bounded index/count; source must not alias destination.
template<std::size_t N,class... T> struct RingColumns {
 std::tuple<std::array<T,N>...> columns{};
 template<std::size_t I> auto& column(){return std::get<I>(columns);}
 template<std::size_t I> const auto& column()const{return std::get<I>(columns);}
 template<std::size_t I,class V> void write(std::size_t start,const V* src,std::size_t count){
  auto& dst=column<I>();start%=N;
  const auto first=std::min(count,N-start);
  std::copy_n(src,first,dst.data()+start);std::copy_n(src+first,count-first,dst.data());
 }
 template<std::size_t I,class V> void fill(std::size_t start,V value,std::size_t count){
  auto& dst=column<I>();for(std::size_t n=0;n<count;++n)dst[(start+n)%N]=value;
 }
};
}}
'''
(inc/'runtime_ring_columns.hpp').write_text(header)
p=O/'src/LimiterIsland.h';s=p.read_text();t=s.replace('#include <array>','#include <array>\n#include <dsp_lab/runtime_ring_columns.hpp>')
needle='    struct Path {'
adapter='''    struct History {
        dsp_lab::runtime::RingColumns<128,double,double,float,float,float,double,bool,bool> data;
        History(){data.column<4>().fill(.9f);data.column<5>().fill(1.);}
        Frame operator[](std::size_t i)const {
            Frame f;f.input[0]=data.column<0>()[i];f.input[1]=data.column<1>()[i];
            f.legacy[0]=data.column<2>()[i];f.legacy[1]=data.column<3>()[i];
            f.knee=data.column<4>()[i];f.gain=data.column<5>()[i];
            f.active=data.column<6>()[i];f.post=data.column<7>()[i];return f;
        }
        void capture(std::size_t start,const double* l,const double* r,const float* k,const float* ll,const float* lr,const double* g,bool a,bool p,std::size_t n){
            data.write<0>(start,l,n);data.write<1>(start,r,n);data.write<2>(start,ll,n);data.write<3>(start,lr,n);
            data.write<4>(start,k,n);data.write<5>(start,g,n);data.fill<6>(start,a,n);data.fill<7>(start,p,n);
        }
    };
'''
t=t.replace(needle,adapter+needle).replace('const std::array<Frame,128>& history','const History& history').replace('std::array<Frame,128> history{};','History history{};')
needle='        for(int n=0;n<count;++n){auto& f=history[(cursor+std::uint64_t(n))&127];f.input[0]=left[n];f.input[1]=right[n];f.legacy[0]=legacyL[n];f.legacy[1]=legacyR[n];f.knee=knees[n];f.gain=gains[n];f.active=active;f.post=post;}'
assert needle in t;t=t.replace(needle,'        history.capture(cursor&127,left,right,knees,legacyL,legacyR,gains,active,post,count);')
p.write_text(t);(H/'candidate.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
(H/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_ring_columns.hpp')))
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
res=dict(worker_id='061',question='SoA history and batched capture versus Frame layout',kind='experiment',status='tested',method='Full actual059/041/043 native ARM64 wrapper; generic fixed column ring private DSP Lab proposal plus plugin-specific Frame adapter. Capture copies each channel/control column in at most two contiguous pieces. History order and capture-after-warm semantics unchanged. Complete original records unfitted.',commands=[cmd],candidate_path=str(O/'auto.dylib'),scalar_results={'cases':len(rows),'exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows),'unequal_words':sum(r['metrics']['unequal_float_words'] for r in rows),'trace_exact_cases':sum(r['trace_exact'] for r in rows)},cases=rows,hashes={n:sha256(O/'src'/n) for n in ['FatstackCore.h','LimiterIsland.h']},limits=['No CPU/cache-miss timing or hardware/listening claim. Storage footprint is not speed.','Generic write precondition count<=N; original capture count<=64 and ring capacity128. No allocation and no floating-point arithmetic in shared ring.','Native48k/37-frame finite cohort; complete SDK lifecycle/state and other rates remain unqualified.','Full column reads reconstruct Frame values; compiler scalarization/cache traffic unmeasured.','Retains059 numerical proxy/overflow limitations and043 approximation/reference limitations.'])
res['hashes'].update(binary=sha256(O/'auto.dylib'),recipe=sha256(Path(__file__)),shared_header=sha256(inc/'runtime_ring_columns.hpp'))
write_json(H/'result.json',res);print(res['scalar_results'])
