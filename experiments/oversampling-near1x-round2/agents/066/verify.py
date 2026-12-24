from pathlib import Path
import json,subprocess
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r2-066');res=json.loads((H/'result.json').read_text())
cpp=r'''#include <dsp_lab/runtime_ring_spans.hpp>
#include <array>
#include <cassert>
#include <cstdio>
int main(){unsigned checks=0,negative=0;
for(unsigned start=256;start<384;++start)for(unsigned count=1;count<=64;++count){
 std::array<unsigned,128>a,b;for(unsigned k=start-128;k<start;++k)a[k&127]=b[k&127]=k;
 for(unsigned n=0;n<count;++n)a[(start+n)&127]=start+n;
 unsigned spans=0;dsp_lab::runtime::ring_spans(128,start,count,[&](auto dst,auto src,auto size){++spans;for(unsigned n=0;n<size;++n)b[dst+n]=start+src+n;});
 assert(a==b&&spans<=2);
 // Previous32 plus all current data remain addressable after each bounded capture.
 for(unsigned k=start-32;k<start+count;++k){assert(b[k&127]==k);++checks;}
 // Unsafe whole128-frame callback staging before rendering first64 loses preceding knees.
 auto unsafe=b;for(unsigned n=0;n<128;++n)unsafe[(start+n)&127]=start+n;
 negative+=unsafe[(start-16)&127]!=(start-16);
}
printf("{\"support_checks\":%u,\"unsafe_batch_witnesses\":%u,\"span_cases\":8192}\n",checks,negative);
assert(negative==8192);}
'''
(H/'ring_test.cpp').write_text(cpp)
base=res['commands'][0];cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(O/'dsp-lab/src/dsp_lab/include'),str(H/'ring_test.cpp'),'-o',str(O/'ring-test')]
subprocess.run(cmd,check=True,capture_output=True);out=subprocess.run([str(O/'ring-test')],check=True,capture_output=True,text=True);res['scalar_results'].update(json.loads(out.stdout));res['commands'].append(cmd)
# Retain the actual SDK/event matrix, comparing against the unchanged059 source.
src=Path('/private/tmp/fatstack-r2-059/matrix.cpp').read_text().replace('/private/tmp/fatstack-r2-059/src',str(O/'src')).replace('/private/tmp/fatstack-r2-041/auto.dylib','/private/tmp/fatstack-r2-059/auto.dylib');(H/'events.cpp').write_text(src)
cmd=[str(H/'events.cpp') if x==str(O/'src/Fatstack.cpp') else str(O/'events') if x==str(O/'auto.dylib') else x for x in base if x not in ['-shared','-dynamiclib']]
subprocess.run(cmd,check=True,capture_output=True);out=subprocess.run([str(O/'events')],check=True,capture_output=True,text=True);res['event_matrix']=json.loads(out.stdout);res['commands'].append(cmd)
res['hashes'].update(events_source=sha256(H/'events.cpp'),events_binary=sha256(O/'events'),ring_source=sha256(H/'ring_test.cpp'),ring_binary=sha256(O/'ring-test'),verify=sha256(Path(__file__)))
res['conclusion']='Retain <=64-frame chunk boundaries: contiguous two-span AoS capture is exact in tested wrapper cohort and event matrix; whole128 batching fails8192 support witnesses. Distinct from060 final copy and061 SoA layout. No measured CPU benefit or promotion.'
res['limits']=[x for x in res['limits'] if 'column' not in x.lower()];res['limits'].append('Generic span API count<=capacity; Fatstack adapter continues count<=64. Last32 support checked after writes; prior80 warm/detector reads must occur BEFORE writes. Not a deferred cross-chunk implementation.')
res['failures']=['Negative control staging128 current frames before first64 render overwrites required previous16 knee samples in all8192 start/count witnesses.']
write_json(H/'result.json',res);print(res['scalar_results']);print(res['event_matrix'])
