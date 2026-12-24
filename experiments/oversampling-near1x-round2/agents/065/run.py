from pathlib import Path
import json,subprocess,shutil,sys,difflib,importlib.util,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r2-065');OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('r',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
basecmd=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text())['commands'][0]
commands=[];libs={}
for name,base in [('cmsis_lut',Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau')),('simd043',Path('/private/tmp/fatstack-r2-043'))]:
 dest=OUT/name;shutil.copytree(base/'src',dest/'src',dirs_exist_ok=True)
 p=dest/'src/LimiterIsland.h';old=p.read_text()
 new=old.replace('previous=mode;mode=requested;remaining=fadeFrames;','previous=mode;mode=requested;remaining=0;')
 start=new.index('        void render(')
 end=new.index('    };',start)
 render=new[start:end]
 prime=render.replace('void render(', 'void prime(')
 prime=prime.replace('if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}', 'if(linearOnly){fused[c].primeHistory(in.data(),std::size_t(count));continue;}')
 prime=prime.replace('up[c].process(in.data(),hi.data(),std::size_t(count));', 'const int skip=std::max(0,count-32); up[c].primeHistory(in.data(),std::size_t(skip)); up[c].process(in.data()+skip,hi.data(),std::size_t(count-skip)); start+=skip; count-=skip;')
 prime=prime.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));', 'down[c].primeHistory(hi.data(),std::size_t(count*factor)); start-=skip; count+=skip;')
 new=new[:start]+prime+new[start:]
 new=new.replace('path.render(history,first,int(cursor-first))','path.prime(history,first,int(cursor-first))')
 p.write_text(new);(HERE/(name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
 cmd=[v.replace('/private/tmp/fatstack-r2-043/src/',str(dest/'src')+'/').replace('/private/tmp/fatstack-r2-043/auto.dylib',str(dest/'auto.dylib')) for v in basecmd];cmd.insert(1,"-I/private/tmp/fatstack-r2-065/dsp-lab/src/dsp_lab/include");commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 libs[name]=(Path('/private/tmp/fatstack-r2-064')/name/'auto.dylib',dest/'auto.dylib')
# Fatstack-only actual ABI adapter, reuse original transport and shared signals/metrics.
host=(ROOT/'experiments/adaptive-oversampling/host.cpp').read_text();host=host.replace('if(policy==7&&cursor>=std::size_t(rate*3/4))select(2);','if(policy==7){const int modes[]={3,2,1,3,1,2};select(modes[(cursor/16384)%6]);}')
(OUT/'host.cpp').write_text(host)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include',str(OUT/'host.cpp'),'-o',str(OUT/'host')];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
rows=[];raw={}
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(workload,48000)
 for block in [37,511]:
  for name,(base,candidate) in libs.items():
   for policy in ['8x','switch_8_to_4']:
    outputs=[]
    for tag,lib in [('baseline',base),('direct',candidate)]:
     args=SimpleNamespace(output=OUT,plugin=lib);trace=OUT/(name+'-'+workload+'-'+str(block)+'-'+policy+'-'+tag+'.json')
     cmd=study.command(args,'render',48000,block,controls,policy,False,len(x))+[str(trace)];y=render_float32(cmd,x);outputs.append(y);raw[name+'_'+workload+'_'+str(block)+'_'+policy+'_'+tag]=y
    a,b=outputs;rows.append(dict(library=name,workload=workload,block=block,schedule=policy,metrics=study.score(a,b,48000),input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),baseline_sha256=hashlib.sha256(a.tobytes()).hexdigest(),direct_sha256=hashlib.sha256(b.tobytes()).hexdigest(),baseline_adjacent_peak=float(np.max(np.abs(np.diff(a.astype(float),axis=0)))),direct_adjacent_peak=float(np.max(np.abs(np.diff(b.astype(float),axis=0))))))
np.savez(OUT/'complete-records.npz',**raw)
result=dict(worker_id='065',question='Direct warmed linear-fused handover without512 duplicate fade frames, repeated explicit ceilings',kind='experiment',status='measured',method='NativeAppleARM64 fullSDK. Plugin-only change sets remaining=0 in automatic change after64frame warm; begin explicit ceiling changes already immediate. Same factor static8x plus repeated8/4/2/8/2/4 every16384frames using exact hostcallback boundaries at37/511. Four complete original stereo CPU records including startup/tails; no fitting or omitted samples. SharedDSP Lab signals/metrics/provenance/transport reused; no new generic mechanism.',commands=commands,cases=rows,scalar_results=dict(cases=len(rows),screens=sum(r['metrics']['screen_pass'] for r in rows),worst_peak_dbfs=max(r['metrics']['residual_peak_dbfs'] for r in rows),worst_rms_dbfs=max(r['metrics']['residual_rms_dbfs'] for r in rows)),candidate_paths={n:str(v[1]) for n,v in libs.items()},hashes={str(p):sha256(p) for p in [Path(__file__),OUT/'host.cpp',OUT/'host',OUT/'complete-records.npz',*[v for t in libs.values() for v in t]]},conclusion='Bounded direct handover preservation measured against inherited512fade using identical records and schedules. This compares handover implementations, not an independent changing-factor quality oracle. Explicit ceiling decrease behavior is identical in both, so those differences cannot qualify existing hardhandover fidelity.',limits=['No CPU timing, hardware, listening or worstcase guarantee.64frame replay remains.','No independent ideal oracle for factor changes; existing begin() hard switches unchanged. Adjacent sample peaks are diagnostics not audibility or click thresholds.','No direct internal pathrender counter; source branch excludes duplicate fade render, actual CPU savings unmeasured.','Native only, engineering screens are not exact numerical or all-input transparency. Existing filter/upstreamalias/reference limits persist.'])
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
