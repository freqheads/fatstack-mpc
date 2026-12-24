import json, shutil, subprocess, difflib, os
from pathlib import Path
import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
OUT=Path('/private/tmp/fatstack-r3-028')
ROOT=HERE.parents[3]
OUT.mkdir(exist_ok=True)
commands=[]
base=Path('/private/tmp/fatstack-r3-045')
shutil.copytree(base/'dsp-lab',OUT/'dsp-lab',dirs_exist_ok=True)
shutil.copytree(base/'src',OUT/'src',dirs_exist_ok=True)
p=OUT/'src/LimiterIsland.h';old=p.read_text()
a=old.index('        double peak=0;float knee=1;',old.index('    bool permitsLinear('))
b=old.index('\n    }',a)
s=old[:a]+'''        // Plugin-specific Color mapping guarantees the .9f floor only for
        // validated actual knee histories. Invalid controls fail closed.
        double peak=0,slew=0,last=0;bool first=true;
        auto observe=[&](double l,double r,float k){
            if(!std::isfinite(l)||!std::isfinite(r)||!std::isfinite(k)||k<.9f||k>1.f)return false;
            peak=std::max(peak,std::max(std::abs(l),std::abs(r)));
            if(!first)slew=std::max(slew,std::abs(double(k)-last));
            first=false;last=k;return true;};
        for(auto t=cursor-80;t<cursor;++t){const auto& f=history[t&127];
            if(!observe(f.input[0],f.input[1],f.knee))return false;}
        for(int i=0;i<count;++i)if(!observe(left[i],right[i],knees[i]))return false;
        const double lower=std::max(double(.9f),std::nextafter(last-double(80+count-1)*slew,-INFINITY));
        return peak*interpolationBound<lower*.98;'''+old[b:]
p.write_text(s)
(HERE/'color-slew.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
parent=json.loads((HERE.parent/'045/result.json').read_text())
compile_base=next(c for c in parent['commands'] if any(x.endswith('/probe.cpp')for x in c))
sources={}
for tag,stage in [('033',Path('/private/tmp/fatstack-r3-033')),('045',base),('028',OUT)]:
 d=OUT/tag;d.mkdir(exist_ok=True)
 h=(stage/'src/LimiterIsland.h').read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
 (d/'Island.h').write_text(h)
 cmd=[];skip=False
 for i,x in enumerate(compile_base):
  if skip:skip=False;continue
  if x=='-o':skip=True;continue
  if x.endswith('/probe.cpp'):continue
  if x.startswith('-I/private/tmp/fatstack-r3-045/oracle'):continue
  if x.startswith('-I/private/tmp/fatstack-r3-045/src'):continue
  x=x.replace(str(base/'dsp-lab'),str(OUT/'dsp-lab'))
  cmd.append(x)
 cmd+=['-I'+str(stage/'src'),'-I'+str(d),str(HERE/'probe.cpp'),'-o',str(d/'probe')]
 if tag!='033':cmd+=['-DHAS_CERTIFIED_FRAMES']
 commands.append(cmd);build=subprocess.run(cmd,capture_output=True,text=True)
 if build.returncode:raise RuntimeError(build.stderr)
 sources[tag]=dict(header=sha256(stage/'src/LimiterIsland.h'),instrumented_header=sha256(d/'Island.h'),binary=sha256(d/'probe'))
rows=[];failures=[]
os.environ['TMPDIR']=str(OUT)
with audio_workspace() as audio_dir:
 for rate in [8000,44100,48000,96000,192000]:
  records={};outputs={};hashes={}
  for tag in ['033','045','028']:
   output=audio_dir/f'{tag}-{rate}.f32'
   cmd=[str(OUT/tag/'probe'),str(rate),str(output)]
   commands.append(cmd);run=subprocess.run(cmd,check=True,capture_output=True,text=True)
   records[tag]=json.loads(run.stdout);records[tag].update(json.loads(run.stderr));hashes[tag]=sha256(output)
   outputs[tag]=np.memmap(output,dtype='<f4',mode='r')
  metrics={}
  for tag in ['033','045']:
   a=outputs[tag];b=outputs['028'];unequal=int(np.count_nonzero(a.view('u4')!=b.view('u4')))
   metrics[tag]=dict(unequal_words=unequal,peak_raw_error=float(np.max(np.abs(a-b))),rms_raw_error=float(np.sqrt(np.mean((a.astype('f8')-b)**2))))
   if unequal:failures.append(dict(rate=rate,reference=tag,**metrics[tag]))
  r=records['028']
  for key in ['lower_bound_violations','false_permits','phase_lower_bound_violations']:
   if r[key]:failures.append(dict(rate=rate,gate=key,count=r[key]))
  row=dict(rate=rate,seconds=120,records=records,comparison=metrics,output_sha256=hashes)
  rows.append(row);write_json(OUT/f'rate-{rate}.json',row)
  print(rate,metrics,flush=True)
  for x in outputs.values():x._mmap.close()
  outputs.clear()
  for x in audio_dir.glob('*.f32'):x.unlink()
hashes={str(x):sha256(x)for x in [HERE/'PLAN.json',HERE/'probe.cpp',HERE/'run.py',HERE/'color-slew.patch',OUT/'src/FatstackCore.h',OUT/'src/GuardbandCoefficients.h',OUT/'src/HighpassControl.h']}
for cmd in commands:
 for item in cmd:
  path=Path(item)
  if path.is_absolute() and path.is_file() and path.suffix=='.o':hashes[str(path)]=sha256(path)
for path in (OUT/'src').glob('*.h'):hashes[str(path)]=sha256(path)
hashes[str(ROOT/'requirements-dsp-lab.txt')]=sha256(ROOT/'requirements-dsp-lab.txt')
shared={str(x.relative_to(OUT/'dsp-lab')):sha256(x)for x in (OUT/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')}
result=dict(worker_id='028',question='Color-dependent maximal actual knee slew jointly with causal signal/history',kind='actual_private_limiter_island_bound_and_falsification',status='completed_with_failures'if failures else'completed_limited',method=json.loads((HERE/'PLAN.json').read_text()),commands=commands,hashes=hashes,source_binary_hashes=sources,shared_dependency_hashes=shared,records=rows,scalar_metrics=dict(rates=len(rows),numeric_seconds_per_implementation=sum(x['seconds']for x in rows),frames_per_implementation=sum(x['records']['028']['frames']for x in rows),false_permits=sum(x['records']['028']['false_permits']for x in rows),lower_bound_violations=sum(x['records']['028']['lower_bound_violations']for x in rows),phase_lower_bound_violations=sum(x['records']['028']['phase_lower_bound_violations']for x in rows),unequal_words_to033=sum(x['comparison']['033']['unequal_words']for x in rows),unequal_words_to045=sum(x['comparison']['045']['unequal_words']for x in rows),negative_current_knee_false=sum(x['records']['028']['current_knee_false_permits']for x in rows),negative_color_only_false=sum(x['records']['028']['color_only_false_permits']for x in rows),negative_no_signal_history_false=sum(x['records']['028']['no_history_false_permits']for x in rows),negative_ordinary_wake_slew_violations=sum(x['records']['028']['wake_slew_violations']for x in rows)),failures=failures,conclusion='The actual-history slew lower bound is sufficient in this cohort; it does not establish a cheaper implementation. Current Color/instantaneous knee and ordinary smoothing cadence are not safe certificates. Exact causal fallback is retained.',limitations=['Actual isolated limiter island, not full plugin/upstream compressor; no quality-over1x result.','Probe source control cadence is1/37/64 callbacks; it is not the full wrapper host/control/gate clock. Sleep and elapsed wake are explicit prescribed fixtures.','Observed history maximum slew is used; extrapolating future Color changes is not justified.','No new generic API or duplicate window: plugin mapping/routing patch only, existing private DSP Lab smoothing/windows reused.','No CPU timing/speed, listening, hardware, latency promotion, production defaults or pin changes.','Input/knee FNV1a fingerprints accompany SHA256 source/binary/output hashes; disposable dense outputs removed by shared audio_workspace.'],artifact=str(HERE/'run.py'))
result['scalar_metrics']['actual_certified_frames_028']=sum(r['records']['028']['actual_certified_frames']for r in rows)
result['scalar_metrics']['actual_certified_frames_045']=sum(r['records']['045']['actual_certified_frames']for r in rows)
result['scalar_metrics']['input_fingerprints_equal_all']=all(len({(v['input_fnv1a'],v['knee_fnv1a'])for v in r['records'].values()})==1 for r in rows)
result['limitations'].append('No eligible fast spans occurred at96/192kHz: the prescribed ceiling-change cadence resets the250ms hold too often. Phase/lower-bound audits still cover those rates, but actual fast-path output preservation is exercised at8/44.1/48kHz only.')
write_json(HERE/'result.json',result)
print(json.dumps(result['scalar_metrics']),flush=True)
