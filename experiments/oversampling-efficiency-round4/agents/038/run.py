from pathlib import Path
import shutil, subprocess, hashlib, json, difflib, datetime
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-038')
BASE=Path('/private/tmp/fatstack-r3-post-balanced')
HEADER=r'''#pragma once
#include <array>
#include <cstdint>
#include <limits>
namespace dsp_lab::runtime {
// Caller owns observation identity and event delivery. Single audio-thread use.
class DetectorPermitCache {
public:
 enum class Event : unsigned {control,rate,reset,event};
 struct Key {
  std::array<std::uint64_t,4> generations{};
  std::uint64_t serial=0,observation=0,first=0,count=0;
  bool operator==(const Key& b)const {return generations==b.generations && serial==b.serial && observation==b.observation && first==b.first && count==b.count;}
 };
private:
 std::array<std::uint64_t,4> generations{};
 std::uint64_t serial=0;
 Key saved{};
 bool valid=false,value=false,pending=false,poisoned=false;
 void advance(std::uint64_t& n){if(n==std::numeric_limits<std::uint64_t>::max())poisoned=true;else ++n;}
 bool current(const Key& k)const {return !poisoned && !pending && k.serial==serial && k.generations==generations && k.count && k.first<=std::numeric_limits<std::uint64_t>::max()-k.count;}
public:
 void invalidate(Event e){valid=false;advance(generations[unsigned(e)]);advance(serial);}
 void setPending(bool p){if(p!=pending){valid=false;advance(serial);pending=p;}}
 Key key(std::uint64_t observation,std::uint64_t first,std::uint64_t count)const {return {generations,serial,observation,first,count};}
 bool store(const Key& k,bool permit){if(!current(k))return false;saved=k;value=permit;valid=true;return true;}
 // A hit may contain a negative result; the return value means found, not permit.
 bool lookup(const Key& k,bool& permit)const {permit=false;if(!valid||!current(k)||!(saved==k))return false;permit=value;return true;}
};
}
'''
PROBE=r'''#include <dsp_lab/runtime_detector_permit_cache.hpp>
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <cassert>
#include <cmath>
#include <iostream>
using C=dsp_lab::runtime::DetectorPermitCache;
int main(){unsigned checks=0,invalidations=0,hits=0,negativeHits=0; bool p=false;
 auto check=[&](bool v){++checks;assert(v);};
 C c; auto k=c.key(1,0,64);check(!c.lookup(k,p));check(c.store(k,true));check(c.lookup(k,p)&&p);++hits;
 for(unsigned e=0;e<4;++e){auto old=c.key(1,0,64);check(c.store(old,true));c.invalidate(C::Event(e));++invalidations;check(!c.lookup(old,p)&&!p);check(!c.store(old,true));auto fresh=c.key(1,0,64);check(c.store(fresh,true));check(c.lookup(fresh,p)&&p);++hits;}
 auto old=c.key(2,64,37);check(c.store(old,true));c.setPending(true);check(!c.lookup(old,p));check(!c.store(c.key(2,64,37),true));c.setPending(false);check(!c.store(old,true));check(!c.lookup(old,p));
 auto negative=c.key(3,101,1);check(c.store(negative,false));check(c.lookup(negative,p)&&!p);++negativeHits;
 check(!c.lookup(c.key(4,101,1),p));check(!c.lookup(c.key(3,102,1),p));check(!c.lookup(c.key(3,101,2),p));check(!c.store(c.key(3,0,0),true));check(!c.store(c.key(3,UINT64_MAX,2),true));
 // Actual baseline shared detector window: observations include quiet, hot,
 // silence and opposite-channel transients; compare direct and cached permits.
 dsp_lab::runtime::MonotonicWindow<double,81> peak;
 unsigned directCalls=0,cacheReuses=0,permits=0,denials=0,mismatches=0;
 for(unsigned n=0;n<2048;++n){double l=n%257==0?2.0:0.01;double r=n%509==0?-3.0:0.02;double m=peak.push(std::max(std::abs(l),std::abs(r)));bool direct=m*1.8<0.9*0.98;++directCalls;
  if(n%211==0){c.invalidate(C::Event::control);++invalidations;}
  auto q=c.key(100+n,n,1);check(c.store(q,direct));for(int repeat=0;repeat<3;++repeat){check(c.lookup(q,p));++cacheReuses;if(p!=direct)++mismatches;}if(direct)++permits;else ++denials;
 }
 // Negative control: generation-free cache would accept each stale permit.
 unsigned naiveStaleAccepts=0,guardedStaleAccepts=0;
 for(unsigned e=0;e<4;++e){auto q=c.key(9000+e,0,37);check(c.store(q,true));bool naive=true;c.invalidate(C::Event(e));++invalidations;naiveStaleAccepts+=naive;guardedStaleAccepts+=c.lookup(q,p)&&p;}
 check(naiveStaleAccepts==4);check(guardedStaleAccepts==0);check(mismatches==0);
 std::cout<<"{\"checks\":"<<checks<<",\"event_invalidations\":"<<invalidations<<",\"initial_hits\":"<<hits<<",\"negative_hits\":"<<negativeHits<<",\"direct_observations\":"<<directCalls<<",\"reuses\":"<<cacheReuses<<",\"permits\":"<<permits<<",\"denials\":"<<denials<<",\"mismatches\":"<<mismatches<<",\"naive_stale_accepts\":"<<naiveStaleAccepts<<",\"guarded_stale_accepts\":"<<guardedStaleAccepts<<"}\n";
}
'''
DOC='''\n## Private DetectorPermitCache proposal (worker 038)\n\n`key(observation, first, count)` snapshots control/rate/reset/event generations.\n`store(key, permit)` accepts only a current nonempty, nonoverflowing span.\n`lookup(key, bool&)` returns hit status and always writes false on a miss; cached\nfalse is a hit. `invalidate(Event)` revokes all old keys before changed controls,\nrate, reset or transport/event semantics take effect. `setPending(bool)` revokes\nkeys on each pending transition and blocks stores/lookups while pending.\n\nCaller must deliver every relevant event, split spans at event boundaries and\nassign a new observation identity whenever samples, history, knee or other\ndetector inputs change (pointer identity is insufficient). Caller owns detector\nmath, generations of observed buffers, and boundary scheduling; this API is not\na detector or authorization to skip future input inspection. Keys cannot be\nreused across cache instances. Single-thread use; no allocations/exceptions,\ninteger comparison only, no audio arithmetic or latency. Overflow poisons cache\nuntil destruction/recreation; no reset can resurrect a key. Recreate only when\nno outstanding keys survive. Count is frames; first is an absolute frame index.\n\nExample: snapshot `auto k=cache.key(observationGeneration,first,count)`, compute\ndetector result on a miss, then `cache.store(k,result)`. A pending precomputed\nobservation requires `setPending(true)` before any boundary operation and\n`setPending(false)` once consumed or discarded; recompute the key afterward.\nRun worker038/run.py for positive, negative and event-boundary behavior checks.\n'''
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Freeze before compile/output; no source checkout mutation.
for name in ('dsp-lab','src'):
 dst=STAGE/name
 if dst.exists():shutil.rmtree(dst)
 shutil.copytree(BASE/name,dst,ignore=shutil.ignore_patterns('__pycache__','.git'))
h=STAGE/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_detector_permit_cache.hpp'
h.write_text(HEADER); (STAGE/'probe.cpp').write_text(PROBE)
d=STAGE/'dsp-lab/docs/RUNTIME_DSP.md';d.write_text(d.read_text()+DOC)
patch=''.join(difflib.unified_diff([],HEADER.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_detector_permit_cache.hpp'))
patch+=''.join(difflib.unified_diff((BASE/'dsp-lab/docs/RUNTIME_DSP.md').read_text().splitlines(True),d.read_text().splitlines(True),fromfile='a/docs/RUNTIME_DSP.md',tofile='b/docs/RUNTIME_DSP.md'))
(HERE/'dsp-lab.patch').write_text(patch);(HERE/'probe.cpp').write_text(PROBE)
flags=['-std=c++17','-O2','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
commands=[]
plan={'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'event-boundary cache correctness, not fidelity or CPU','header_sha256':sha(h),'probe_sha256':sha(STAGE/'probe.cpp'),'inputs':'2048 deterministic scalar window observations, no audio output','policies':['contraction-off','SDK-default-native'],'baseline':'corrected CMSIS post-balanced source tree','no_audio_arithmetic_changes':True}
(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
results=[]
for policy,extra in [('contraction-off',['-ffp-contract=off']),('SDK-default-native',[])]:
 binary=STAGE/policy
 cmd=['clang++',*flags,*extra,'-I'+str(STAGE/'dsp-lab/src/dsp_lab/include'),str(STAGE/'probe.cpp'),'-o',str(binary)];commands.append(cmd)
 build=subprocess.run(cmd,capture_output=True,text=True)
 entry={'policy':policy,'build_exit':build.returncode,'stderr':build.stderr}
 if build.returncode==0:
  commands.append([str(binary)]);run=subprocess.run([str(binary)],capture_output=True,text=True);entry.update(run_exit=run.returncode,stdout=run.stdout,stderr=run.stderr,binary_sha256=sha(binary));entry['scalars']=json.loads(run.stdout) if run.returncode==0 else None
 results.append(entry)
result={'worker':'038','status':'standalone extension implemented and probed; consumer integration deferred','plan':plan,'commands':commands,'results':results,'hashes':{'patch':sha(HERE/'dsp-lab.patch'),'baseline_limiter':sha(BASE/'src/LimiterIsland.h'),'copied_limiter':sha(STAGE/'src/LimiterIsland.h'),'baseline_monotonic_window':sha(BASE/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp')},'failures':[],'limits':['No full-plugin integration, waveform render, fidelity claim, CPU timing, target build or hardware execution.','Cache correctness depends on complete caller event delivery and observation identity; no automatic mutation detection.','Overflow implementation reviewed but not dynamically reached.','17 IDs, preset Output trim, fixed FIR -0.1 dB gain and 32-frame latency are untouched copied source contracts, not freshly executed wrapper checks.','Known prior 8 kHz Color, 44.1 kHz startup, HF response and sustained quiet/replay failures remain unresolved.','Same-instance serial protects event ABA; keys cannot cross cache instances.'],'no_jobs_remaining':True}
for x in results:
 if x['build_exit'] or x.get('run_exit'):result['failures'].append(x)
(HERE/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(results,indent=2))
