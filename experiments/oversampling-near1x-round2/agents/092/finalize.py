from pathlib import Path
import json,importlib.util,subprocess,difflib,hashlib
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-092');p=H/'result.json';d=json.loads(p.read_text())
spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
parents={'direct065':'/private/tmp/fatstack-r2-065/simd043/auto.dylib','simd043':'/private/tmp/fatstack-r2-043/auto.dylib','bounded':'/private/tmp/fatstack-r2-bounded-proxy/auto.dylib'}
for row in d['cases']:
 x,c=m.workload(row['workload'],48000);cmd=[str(O/'host'),'render',parents[row['candidate']],'48000','128',*[str(v) for v in c],str(row.get('policy',3)),'0',str(len(x)),'1'];d['commands'].append(cmd);y=render_float32(cmd,x);row['parent_output_sha256']=hashlib.sha256(y.tobytes()).hexdigest();row['instrumentation_audio_exact']=row['parent_output_sha256']==row['output_sha256']
t=O/'dsp-lab/tests/work_ledger.cpp';t.parent.mkdir(parents=True,exist_ok=True);t.write_text('''#include <dsp_lab/work_ledger.hpp>
#include <cassert>
int main(){dsp_lab::instrumentation::WorkLedger<16,true> a; dsp_lab::instrumentation::WorkLedger<16,false> b;std::uint64_t v[18]{};v[16]=91;v[17]=92;a.add(3,20);a.add(3,8);a.copy(v);assert(v[3]==28&&v[16]==91&&v[17]==92);a.reset();a.copy(v);assert(v[3]==0);b.add(999,55);b.copy(v);for(int i=0;i<16;++i)assert(v[i]==0);assert(v[16]==91&&v[17]==92);static_assert(sizeof(b)==1);}
''')
cmd=['clang++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-std=c++17','-I'+str(O/'dsp-lab/src/dsp_lab/include'),str(t),'-o',str(O/'contracts')];subprocess.run(cmd,check=True);subprocess.run([str(O/'contracts')],check=True);d['commands'] += [cmd,[str(O/'contracts')]]
doc=O/'dsp-lab/docs/api/work_ledger.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# Optional work ledger
`dsp_lab::instrumentation::WorkLedger<N,Enabled>` is an instance-owned unsigned64 counter bank. `add(index,count)` adds arbitrary caller-defined work units with modulo2^64 arithmetic; index<N is required when enabled. `reset()` zeros all counters. `copy(uint64_t* output)` writes exactly N words to caller-owned writable disjoint storage. Disabled specialization stores no counters and has no-op add/reset; copy writes N zeros. No allocation, locks, synchronization, clocks, processing latency or floating-point operations. Calls and reads must be serialized by the caller. Labels, physical work units and placement belong to consumers. Example: WorkLedger<2,true> w; w.add(0,64); uint64_t out[2]; w.copy(out). This instruments executed call/sample volume, not CPU time or instruction counts. Tests exercise reset, disabled behavior and output canaries.
''')
files=[O/'dsp-lab/src/dsp_lab/include/dsp_lab/work_ledger.hpp',doc,t];(H/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(O/'dsp-lab')))) for f in files))
d['scalar_results']['instrumentation_audio_exact_cases']=sum(r['instrumentation_audio_exact'] for r in d['cases']);d['scalar_results']['shared_contract_test_passed']=True;d['hashes']={str(f):sha256(f) for f in [H/'run.py',Path(__file__),O/'host',O/'host.cpp',*files]};d['failures']=['Initial bounded build used065 headers lacking041 copySignalStateFrom; fixed include precedence041 only for bounded.','Existing macOS object deployment-target warnings retained; native execution succeeded.'];d['limits'].append('Bounded physical counts include actual mono-sharing elision; equality-scan/state-copy work is not separately quantified. Ledger covers highrate sample volume rather than every base-rate instruction.');write_json(p,d)
print(json.dumps(d['scalar_results']))
for r in d['cases']: print(r['candidate'],r['workload'],r['legacy7'][5],r['work']['prime_upsampled_channel_samples'],r['work']['upsampled_channel_samples'],r['work']['dual_old_branch_base_frames'])
