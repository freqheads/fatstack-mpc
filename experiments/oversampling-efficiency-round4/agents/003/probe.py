"""Bounded Fatstack tagged-native cache proposal, no timing."""
import json,shutil,subprocess,sys,datetime,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-003/retry2')
assert not STAGE.exists(),'fresh stage required'
STAGE.mkdir();shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('build','dist','*.egg-info','__pycache__','.git'))
inc=STAGE/'dsp-lab/src/dsp_lab/include/dsp_lab'
header='''#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Private proposal: caller key identifies immutable source value until reset.
template<class T, std::size_t Capacity> class TaggedValueCache {
    static_assert(Capacity>0,"positive capacity");
    struct Entry { std::uint64_t key=0; bool valid=false; T value{}; };
    std::array<Entry,Capacity> entries_{};
public:
    void reset() noexcept { for(auto& e:entries_)e.valid=false; }
    template<class Compute> T getOrCompute(std::uint64_t key,Compute&& compute) {
        auto& e=entries_[key%Capacity];
        if(!e.valid||e.key!=key){T next=compute();e.value=next;e.key=key;e.valid=true;}
        return e.value;
    }
};
}}
'''
(inc/'runtime_tagged_value_cache.hpp').write_text(header);(HERE/'runtime_tagged_value_cache.hpp').write_text(header)
f=STAGE/'src/LimiterIsland.h';original=f.read_text();s=original.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_tagged_value_cache.hpp>')
s=s.replace('std::array<Frame,128> history{};','std::array<Frame,128> history{};\n    mutable std::array<dsp_lab::runtime::TaggedValueCache<float,128>,2> nativeCache;')
old='''            const double clipped=delayed.active?fatstackDynamics::softClip(float(delayed.input[channel]),delayed.knee):delayed.input[channel];
            const double post=delayed.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;
            return float(post*delayed.gain);'''
new='''            return nativeCache[channel].getOrCompute(start+std::uint64_t(n)-32,[&](){
                const double clipped=delayed.active?fatstackDynamics::softClip(float(delayed.input[channel]),delayed.knee):delayed.input[channel];
                const double post=delayed.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;
                return float(post*delayed.gain);
            });'''
assert old in s;s=s.replace(old,new);s=s.replace('void reset(int initial){peakWindow.reset();','void reset(int initial){for(auto& c:nativeCache)c.reset();peakWindow.reset();');f.write_text(s)
patch=subprocess.run(['diff','-u','--label','a/src/LimiterIsland.h','--label','b/src/LimiterIsland.h','/dev/stdin',str(f)],input=original,text=True,capture_output=True);(HERE/'fatstack.patch').write_text(patch.stdout)
(HERE/'dsp-lab.patch').write_text('--- /dev/null\n+++ b/src/dsp_lab/include/dsp_lab/runtime_tagged_value_cache.hpp\n@@ -0,0 +1,'+str(len(header.splitlines()))+' @@\n'+''.join('+'+l+'\n' for l in header.splitlines()))
test='''#include <dsp_lab/runtime_tagged_value_cache.hpp>
#include <cassert>
#include <cstring>
#include <limits>
#include <iostream>
int main(){dsp_lab::runtime::TaggedValueCache<float,128> c;int calls=0;
auto one=[&](){++calls;return -0.f;};float a=c.getOrCompute(0,one),b=c.getOrCompute(0,one);assert(calls==1&&std::memcmp(&a,&b,4)==0);
c.getOrCompute(128,[&](){++calls;return 3.f;});c.getOrCompute(0,one);assert(calls==3);
c.reset();c.getOrCompute(0,one);assert(calls==4);
auto max=std::numeric_limits<unsigned long long>::max();assert(c.getOrCompute(max,[]{return 7.f;})==7);assert(c.getOrCompute(0,[]{return 8.f;})==-0.f);
// Negative control: mutating an immutable-key source yields stale output.
float source=2;assert(c.getOrCompute(9,[&]{return source;})==2);source=5;assert(c.getOrCompute(9,[&]{return source;})==2);c.reset();assert(c.getOrCompute(9,[&]{return source;})==5);
std::cout<<"{\\\"signed_zero_exact\\\":true,\\\"same_key_computes_once\\\":true,\\\"slot_collision_recomputed\\\":true,\\\"reset_invalidates\\\":true,\\\"uint64_boundary_checked\\\":true,\\\"mutable_source_negative_control_detected\\\":true}";
}'''
(STAGE/'test.cpp').write_text(test);(HERE/'test.cpp').write_text(test)
lock=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Exact native-output memoization; no fidelity or CPU threshold.',cases=dict(workloads=['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],rate=48000,block=37,factors=['1x','2x','4x','8x'],events=True,policy=['off','sdkdefault']),source_hashes={str(p.relative_to(STAGE)):sha256(p) for p in STAGE.rglob('*') if p.is_file()},limits=['Bounded48k37 only; known8k and44.1 failures remain.','Float signed zero preserved; no fast math. Cache requires immutable key source.','Captured Frame.legacy is placeholder when hot and is not reused.'])
write_json(HERE/'LOCK.json',lock)
result=dict(status='running',commands=[],cases=[],lock_sha256=sha256(HERE/'LOCK.json'),limits=lock['limits'])
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append(dict(argv=cmd,exit=p.returncode,stdout=p.stdout,stderr=p.stderr));assert p.returncode==0,p.stderr;return p
try:
 run(['clang++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-std=c++17','-O2','-ffp-contract=off','-I'+str(inc.parent),str(STAGE/'test.cpp'),'-o',str(STAGE/'test')]);result['unit']=json.loads(run([str(STAGE/'test')]).stdout)
 old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1].endswith('/adaptive.dylib'))
 for policy in ['off','sdkdefault']:
  dest=STAGE/(policy+'.dylib');cc=[v.replace(str(BASE),str(STAGE))for v in cmd];cc[cc.index('-o')+1]=str(dest)
  if policy=='sdkdefault':cc=[v for v in cc if v not in ['-ffp-contract=off','-fno-fast-math']]
  run(cc)
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for policy in ['off','sdkdefault']:
  for name in lock['cases']['workloads']:
   x,controls=recipe.workload(name,48000)
   for factor in lock['cases']['factors']:
    ys={}
    for label,plugin in [('control',Path('/private/tmp/fatstack-r4-001')/policy/'adaptive.dylib'),('cache',STAGE/(policy+'.dylib'))]:
     ys[label],_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,48000,37,controls,factor,True)
    result['cases'].append(dict(policy=policy,name=name,factor=factor,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_hashes={k:hashlib.sha256(y.tobytes()).hexdigest()for k,y in ys.items()},score=study.score(ys['control'],ys['cache'],48000)))
 result['status']='complete';result['summary']=dict(cases=len(result['cases']),word_exact=sum(r['score']['unequal_float_words']==0 for r in result['cases']))
 result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(HERE/'result.json',result)
print(result.get('summary'))
