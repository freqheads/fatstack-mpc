"""Prepare actual callback adapter. Timings require explicit serial quiet window."""
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-swarm-081');P.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('recipe002',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=argparse.ArgumentParser();p.add_argument('--quiet-window-confirmed',action='store_true');p.add_argument('--no-build',action='store_true');p.add_argument('--callbacks',type=int,default=1500);args=p.parse_args()
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+'/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(A/'test.cpp'),'-o',str(P/'host')]
if not args.no_build:subprocess.run(cmd,check=True)
x,controls=m.workload('quiet_bass',48000); x[30000:42000] *= 100; (P/'input.f32').write_bytes(x.tobytes())
base=[str(P/'host'),'/private/tmp/fatstack-stable-island-final/auto.dylib','48000','128',*map(str,controls),'3',str(len(x)),str(args.callbacks)]
result={'worker_id':'081','question':'FIR replay worst callback, raw callback distributions','kind':'experiment','status':'implemented_and_tested','method':'002 quiet_bass fixture, frames30000:42000 multiplied100 to trigger quiet/hot replays. Actual FatstackRun; three complete clips +64 callbacks; continuous cyclic measured state, per-callback DSP Lab measure_batch(0,1), counters and output copies outside measured interval','commands':[cmd],'hashes':{'source':sha256(A/'test.cpp'),'runner':sha256(A/'run.py'),'included_host':sha256(R/'experiments/adaptive-oversampling/host.cpp'),'host':sha256(P/'host'),'library':sha256(Path(base[1])),'input':sha256(P/'input.f32')},'limits':['No timings unless --quiet-window-confirmed; root must schedule serially.','Per-callback clocks/fences included without overhead subtraction; trace counters and output copies between callbacks perturb cache/scheduling.','Native macOS only; not hardware deadline or listening evidence.','Cold quality is different state; warm render is exact same state/input schedule as timing run.','Current Auto2x/8x prototype only; no adaptive ceilings claim.']}
for n in (1,2):
 c=base+[str(P/f'raw{n}.jsonl'),str(P/f'output{n}.f32'),str(int(args.quiet_window_confirmed)),str(P/f'trace{n}.json')];subprocess.run(c,input=x.tobytes(),check=True);result['commands'].append(c)
result['timings_run']=args.quiet_window_confirmed;result['scalar_results']={'deterministic_output_equal':sha256(P/'output1.f32')==sha256(P/'output2.f32'),'trace':json.loads((P/'trace1.json').read_text()),'output_sha256':sha256(P/'output1.f32'),'raw_sha256':sha256(P/'raw1.jsonl')}
rows=[json.loads(s) for s in (P/'raw1.jsonl').read_text().splitlines()];result['scalar_results']['replay_callbacks']=sum(r['replayed_frames']>0 for r in rows)
if args.quiet_window_confirmed:
 for key in ('wall_seconds','cpu_seconds'):
  result['scalar_results'][key+'_quantiles']=dict(zip(('p50','p95','p99','max'),map(float,np.quantile([r[key] for r in rows],[.5,.95,.99,1]))))
 result['scalar_results']['worst_events']=sorted(rows,key=lambda r:r['wall_seconds'],reverse=True)[:20]
result['conclusions']='Runnable raw callback adapter tested without timing; serial timing and worst replay-tail conclusions remain pending.'
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
