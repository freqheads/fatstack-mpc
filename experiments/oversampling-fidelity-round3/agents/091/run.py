"""Untimed FATSTACK warm callback repeatability and cold-state counterfactual."""
import importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
TMP=Path('/private/tmp/fatstack-r3-091')
COORD=HERE.parents[1]/'coordinator'
spec=importlib.util.spec_from_file_location('callback_recipe',COORD/'callback_candidates.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
source=COORD/'callback_host.cpp'
base=ROOT/'experiments/adaptive-oversampling/host.cpp'
actual=Path('/private/tmp/fatstack-r3-callback-host')
# Plugin-specific observer negative control: same measured input schedule, no
# processing before capture. Leave constructor, controls and callback path intact.
s=source.read_text().replace('"../../adaptive-oversampling/host.cpp"',json.dumps(str(base)))
s=s.replace('for(int i=0;i<3*clips+64;++i)operation();','for(int i=0;i<3*clips+64;++i){cursor+=std::min(block,frames-cursor);if(cursor==frames)cursor=0;}')
s=s.replace('<<3*clips+64<<', '<<0<<')
cold_source=HERE/'cold_aligned_host.cpp';cold_source.write_text('// Cold aligned counterfactual: cursor advances, plugin does not process warmup.\n'+s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(cold_source),'-o',str(TMP/'cold-host')]
build=subprocess.run(cmd,capture_output=True,text=True);write_json(HERE/'build.json',{'command':cmd,'returncode':build.returncode,'stdout':build.stdout,'stderr':build.stderr});build.check_returncode()
x,controls=recipe.recipe.workload('quiet_bass',48000);x[30000:42000]*=100
# Retain original clip and injected hot interval unchanged, including the 13-frame tail.
(TMP/'input.f32').write_bytes(x.tobytes())
records=[];cases=[];failures=[]
# Prior corrected harness failures remain in initial-run-failure.json.
source_paths=[source,base,Path(recipe.__file__),Path(recipe.recipe.__file__),cold_source,Path(__file__)]
libs={n:{k:Path('/private/tmp/fatstack-r3-'+n.replace('_','-'))/(k+'.dylib') for k in ['adaptive','fixed']} for n in ['balanced','contiguous','balanced_contiguous']}

def capture(name,lib,block,host,scratch):
 raw=TMP/(name+'.jsonl');trace=TMP/(name+'-trace.json');audio=scratch/(name+'.f32')
 cmd=[str(host),str(lib),'48000',str(block),*map(str,controls),'3',str(len(x)),'1500',str(raw),str(audio),'0',str(trace)]
 r=subprocess.run(cmd,input=x.tobytes(),capture_output=True)
 if r.returncode:
  failures.append({'name':name,'command':cmd,'returncode':r.returncode,'stderr':r.stderr.decode(errors='replace')});raise RuntimeError(name)
 y=np.fromfile(audio,dtype='<f4').reshape(-1,2);rows=[json.loads(line)for line in raw.read_text().splitlines()];t=json.loads(trace.read_text())
 assert len(rows)==1500 and len(y)==sum(z['frames']for z in rows)
 assert all(z['wall_seconds']==z['cpu_seconds']==0 for z in rows) and not t['timings_run']
 assert t['output_frames']==len(y) and np.isfinite(y).all()
 cursor=t['measured_start_cursor']
 for z in rows:
  assert z['cursor']==cursor and z['frames']==min(block,len(x)-cursor)
  cursor=(cursor+z['frames'])%len(x)
 rec={'name':name,'command':cmd,'binary_sha256':sha256(lib),'output_sha256':sha256(audio),'raw_path':str(raw),'raw_sha256':sha256(raw),'trace_path':str(trace),'trace':t,'stderr':r.stderr.decode(errors='replace'),'output_frames':len(y),'finite':True,'logical_events':{k:sum(z[k]for z in rows)for k in ['switches','replayed_frames','safety_upshifts']},'event_callbacks':{k:sum(z[k]>0 for z in rows)for k in ['switches','replayed_frames','safety_upshifts']},'short_callbacks':sum(z['frames']<block for z in rows),'physical_work_events':None,'physical_work_reason':'Exported counters cover selected factor frames, logical replay/switch/upshift only; no detector/history/FIR/tanh/fade physical API.'}
 records.append(rec);return y,rec

provenance={}
for family in libs:
 stage=Path('/private/tmp/fatstack-r3-'+family.replace('_','-'))
 provenance[family]={str(p):sha256(p)for sub in ['src','dsp-lab/src/dsp_lab/include']for p in sorted((stage/sub).rglob('*'))if p.is_file()}
write_json(HERE/'source-provenance.json',provenance)

try:
 with audio_workspace()as scratch:
  for family,pair in libs.items():
   for block in [128,511]:
    label=f'{family}-{block}'
    a,ar=capture(label+'-warm-a',pair['adaptive'],block,actual,scratch)
    b,br=capture(label+'-warm-b',pair['adaptive'],block,actual,scratch)
    f,fr=capture(label+'-fixed8',pair['fixed'],block,actual,scratch)
    c,cr=capture(label+'-cold-aligned',pair['adaptive'],block,TMP/'cold-host',scratch)
    repeat=bool(np.array_equal(a.view('u4'),b.view('u4')))
    events=ar['raw_sha256']==br['raw_sha256']
    row={'family':family,'block':block,'warm_repeatable_words':repeat,'warm_events_repeatable':events,'warm_vs_own_fixed8_words':bool(np.array_equal(f.view('u4'),a.view('u4'))),'warm_vs_own_fixed8':recipe.recipe.study.score(f,a,48000),'warm_vs_cold_aligned':recipe.recipe.study.score(c,a,48000),'cold_warm_same_input_cursor':ar['trace']['measured_start_cursor']==cr['trace']['measured_start_cursor'],'cold_warm_output_words_differ':bool(np.any(a.view('u4')!=c.view('u4'))),'cold_first_2048_max_error':float(np.max(np.abs(a[:2048].astype('f8')-c[:2048].astype('f8')))),'warm_event_totals':ar['logical_events'],'cold_event_totals':cr['logical_events'],'physical_events_available':False}
    cases.append(row)
    if not repeat or not events:failures.append({'case':label,'failure':'repeatability'})
    if not row['warm_vs_own_fixed8_words']:failures.append({'case':label,'failure':'fixed8_word_inequality','metrics':row['warm_vs_own_fixed8']})
    print(label,repeat,events,row['warm_vs_own_fixed8'],flush=True)
except Exception as exc:
 failures.append({'exception':repr(exc)});raise
finally:
 write_json(HERE/'result.json',{'worker_id':'091','question':'Validate warmed callback-tail adapter with repeatable complete output and separate preservation/physical event evidence','kind':'replication_and_negative_control','status':'untimed_complete_physical_telemetry_unavailable' if len(cases)==6 else 'failed','method':'Actual final callback host, current frozen BALANCED/contiguous family adaptive and own fixed8. Twice repeat each 1500-callback warm capture; cold control advances identical input cursor without prior processing. Complete measured-window stereo output; no fit/trim; original 72013-frame input with hot interval retained.','commands':[[sys.executable,str(Path(__file__))]],'source_provenance':{'path':str(HERE/'source-provenance.json'),'sha256':sha256(HERE/'source-provenance.json')},'source_hashes':{str(p):sha256(p)for p in source_paths},'host_binary_hashes':{str(p):sha256(p)for p in [actual,TMP/'cold-host']},'input':{'path':str(TMP/'input.f32'),'sha256':sha256(TMP/'input.f32'),'frames':len(x),'rate':48000,'controls':controls,'hot_interval':[30000,42000],'blocks':[128,511]},'shared_dependency':{'installed_version':__import__('dsp_lab').__version__,'include_header_sha256':sha256(Path('/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/benchmark.hpp'))},'cases':cases,'records':records,'full_failures':failures,'conclusion':'Full warm repeatability, fixed8 preservation, and physical work accounting are separate claims. No CPU clocks invoked. Physical work is unavailable through existing export and cannot be inferred from logical events.','limitations':['No timings, hardware, listening, deadline or speed claim.','Measured output excludes warmup; cold aligned diagnostic is not a complete original-startup preservation record.','Frozen six original kernels only; pending root postfix derivatives require rerun.','No generic infrastructure added; existing DSP Lab workspace/provenance/metrics reused.'],'runnable_artifact':str(Path(__file__))})
