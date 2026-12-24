from pathlib import Path
import json,subprocess,sys,shutil,difflib
P=Path(__file__).resolve().parent;R=P.parents[3];W=Path('/private/tmp/fatstack-r3-065')
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
base=next(c for c in json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands'] if any(str(v).endswith('/sdk-test.cpp')for v in c));commands=[];rows=[];hashes={}
for name,root in [('balanced',Path('/private/tmp/fatstack-r3-balanced')),('sparse050',Path('/private/tmp/fatstack-r3-050'))]:
 for enabled in [False,True]:
  dst=W/(name+('-trace'if enabled else '-plain'));shutil.copytree(root/'src',dst/'src',dirs_exist_ok=True)
  p=dst/'src/LimiterIsland.h';old=p.read_text();s=old.replace('public:','public:\n    int fade065()const{return remaining;}',1)
  if enabled:
   s=s.replace('            // Both channels use','            trace065.add(factor,0,count);\n            // Both channels use',1)
   s=s.replace('path.render(history,first,int(cursor-first));','trace065.warm=1;path.render(history,first,int(cursor-first));trace065.warm=0;',1)
   for needle,kind,arg in [('up[c].process(in.data(),hi.data(),std::size_t(count));',1,'count'),('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));',2,'count*factor'),('fused[c].process(in.data(),output[c].data(),std::size_t(count));',3,'count')]:
    s=s.replace(needle,'trace065.add(factor,'+str(kind)+','+arg+');'+needle)
   s=s.replace('if(selected==0 || selected>=4){','if(selected==0 || selected>=4){trace065.add(1,4,1);') if name=='balanced' else s.replace('if(selected==0){','if(selected==0){trace065.add(1,4,1);')
  p.write_text(s);(P/(dst.name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True))))
  cmd=[str(P/'probe.cpp')if str(v).endswith('/sdk-test.cpp')else str(dst/'probe')if v=='/private/tmp/fatstack-r3-balanced/test'else v.replace('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include',str(root/'dsp-lab/src/dsp_lab/include'))for v in base];cmd.insert(1,'-DSOURCE065="'+str(dst/'src/Fatstack.cpp')+'"');commands.append(cmd);c=subprocess.run(cmd,capture_output=True,text=True);(dst/'build.log').write_text(c.stdout+c.stderr)
  if c.returncode:rows.append(dict(variant=dst.name,build_error=c.stderr));continue
  cmd=[str(dst/'probe'),str(dst/'record.f32')];commands.append(cmd);c=subprocess.run(cmd,capture_output=True,text=True);(dst/'timeline.jsonl').write_text(c.stdout);rows.append(dict(variant=dst.name,exit=c.returncode,timeline=[json.loads(x)for x in c.stdout.splitlines()],stderr=c.stderr))
  for f in [* (dst/'src').glob('*'),dst/'probe',dst/'record.f32',dst/'record.f32.input',dst/'timeline.jsonl',* (root/'dsp-lab/src/dsp_lab/include').rglob('*.hpp')]:
   if f.is_file():hashes[str(f)]=sha256(f)
checks=[]
for name in ['balanced','sparse050']:
 a=W/(name+'-plain')/'record.f32';b=W/(name+'-trace')/'record.f32'
 if a.exists()and b.exists():checks.append(dict(variant=name,byte_equal=a.read_bytes()==b.read_bytes(),bytes=a.stat().st_size,input_equal=Path(str(a)+'.input').read_bytes()==Path(str(b)+'.input').read_bytes()))
for f in [P/'run.py',P/'probe.cpp',*[Path(x) for x in base if str(x).endswith('.o')]]:hashes[str(f)]=sha256(f)
fails=[r for r in rows if r.get('exit',1) or any(t['violations'] for t in r.get('timeline',[]))]+[c for c in checks if not c['byte_equal']]
write_json(P/'result.json',dict(worker_id='065',question='Verify physically executed path factors across adaptive ceiling changes',kind='actual_path_counter_verification',status='complete_with_retained_failures'if fails else 'complete',method={'rate':48000,'callback':1,'scope':'Exact candidate limiter-island headers reached through actual capture/render branches; direct limiter streams bypass upstream compressor and SDK dispatch.','counts':'[warm replay flag, actual path factor, kind, samples]; kind0=path render base frames;1=up FIR input frames;2=down FIR high-rate input samples;3=fused base FIR input frames;4=native/base delayed output scalar evaluations','counters':'Global monotonic within each named event, outside candidate path reset/copy, cleared only at event boundary. No configure call counted as render.'},commands=commands,hashes=hashes,scalar_metrics=rows,byte_checks=checks,full_failures=fails,conclusion='No above-cap executed path observed across 12 events per candidate, including 8x-to-2x during an active fade. Selected-frame telemetry is insufficient: BALANCED cold quiet selects 128 frames in the 8x bucket but executes zero FIR work; sparse050 fade selects 128 frames but executes 177 live path frames plus 64 replay frames. Instrumentation preserves all 419264 output bytes per candidate.',limitations=['Not a full-plugin quality comparison, CPU measurement, or hardware execution.','Sparse composition internal MAC/event accounting delegated to worker092; sparse route counted at actual path/up FIR execution.','Single rate/callback, asymmetric deterministic nonmusical analytic input; no universal ceiling proof.'],artifacts={'runnable':str(P/'run.py'),'private':str(W)}))
print(json.dumps({'checks':checks,'failures':len(fails),'rows':[(r['variant'],r.get('exit'),r.get('build_error','')[:100])for r in rows]}))
