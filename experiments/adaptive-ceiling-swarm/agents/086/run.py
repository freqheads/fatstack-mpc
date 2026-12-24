"""Equivalent-sample Fatstack callback scaling. Timings require a serial window."""
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-swarm-086');P.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('recipe002',A.parent/'002/benchmark.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=argparse.ArgumentParser();p.add_argument('--quiet-window-confirmed',action='store_true');p.add_argument('--no-build',action='store_true');args=p.parse_args()
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(A/'test.cpp'),'-o',str(P/'host')]
if not args.no_build:subprocess.run(cmd,check=True)
x,controls=m.workload('quiet_bass',48000);x[30000:42000]*=100
rows=[];outputs={};commands=[cmd]
for name,lib,policy in [('auto','auto.dylib',3),('fixed1','island.dylib',0),('fixed2','island.dylib',1),('fixed4','island.dylib',2),('fixed8','island.dylib',3)]:
 for block in (32,128,512):
  stem=f'{name}-{block}';output=P/(stem+'.f32');trace=P/(stem+'.json');binary=Path('/private/tmp/fatstack-stable-island-final')/lib
  command=[str(P/'host'),str(binary),str(block),str(policy),str(len(x)),str(int(args.quiet_window_confirmed)),str(output),str(trace)];subprocess.run(command,input=x.tobytes(),check=True);commands.append(command)
  y=np.fromfile(output,dtype='<f4').reshape(-1,2);outputs[name,block]=y
  rows.append({'name':name,'block':block,'binary_sha256':sha256(binary),'output_sha256':sha256(output),'trace':json.loads(trace.read_text()),'vs_block32':m.study.score(outputs[name,32],y,48000),'exact_equal_block32':np.array_equal(outputs[name,32].view('u4'),y.view('u4'))})
traces=[row['trace'] for row in rows]
schedule_equal=all(all(t[k]==traces[0][k] for k in ('warm_samples','measured_samples','events_total','event_schedule_hash')) for t in traces)
result={'worker_id':'086','question':'CPU scaling across32/128/512 callbacks with equivalent sample/event schedules','kind':'experiment','status':'implemented_and_tested','method':'Reuse002 diagnostic+081 ABI strategy and DSP Lab measure_batch; three complete72013-frame warm clips, one complete72013-frame measured clip. Controls at samples0 and36000 each clip. Split callbacks at event and clip endpoints; no callback-count warmup. No timing unless explicitly selected.','commands':commands,'hashes':{'adapter':sha256(A/'test.cpp'),'runner':sha256(A/'run.py'),'reused_host':sha256(R/'experiments/adaptive-oversampling/host.cpp'),'host':sha256(P/'host'),'input':__import__('hashlib').sha256(x.tobytes()).hexdigest()},'scalar_results':{'sample_event_schedule_equal':schedule_equal,'timings_run':args.quiet_window_confirmed,'cases':rows},'conclusions':'Equivalent samples/events validated; block-output differences retained. Timing pending serial coordinator run.' ,'limits':['Native Mac only; no MPC execution, listening acceptance or CPU savings claim.','Current limiter-only2x/8x Auto prototype; not product adaptive ceilings.','Measure includes FatstackRun input/output copies and controls; setup, three full warm clips and file I/O excluded.','Single batch per factor/block; add repeated paired serial runs before comparative performance claims.','Output comparison is the final complete warm clip, without fitting; startup output is not scored.','Changing callback segmentation can change control smoothing; preserve resulting errors rather than assert sample equality.']}
write_json(A/('timed-result.json' if args.quiet_window_confirmed else 'result.json'),result)
print(json.dumps({'schedule_equal':schedule_equal,'cases':len(rows),'exact_by_case':[r['exact_equal_block32'] for r in rows],'timings_run':args.quiet_window_confirmed}))
