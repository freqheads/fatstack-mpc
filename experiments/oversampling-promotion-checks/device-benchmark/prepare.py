"""Prepare an immutable standalone MPC-XL benchmark payload; never connect/install."""
from pathlib import Path
import datetime,importlib.util,json,os,shutil,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-promotion-device-benchmark');assert not T.exists()and not(A/'PREPARE-PLAN.json').exists(),'Fresh stage required'
T.mkdir();payload=T/'payload';payload.mkdir();sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk');zig=sdk/'.sdk-tools/zigenv/lib/python3.13/site-packages/ziglang/zig';include=Path('/private/tmp/fatstack-r4-noise-package/wheel-venv/lib/python3.13/site-packages/dsp_lab/include')
sources={'host':R/'experiments/stable-oversampling/auto_host.cpp','process-host':R/'experiments/oversampling-efficiency-round4/coordinator/process_call_host_final.cpp'}
libraries={'released.so':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/FreqHeads - VST - Fatstack/VST/fatstack-arm64.so'),'adaptive.so':Path('/private/tmp/fatstack-promotion-target-builds/adaptive-arm64.so'),'fixed.so':Path('/private/tmp/fatstack-promotion-target-builds/fixed-arm64.so')}
recipe=R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py';commands=[]
for label,source in sources.items():commands.append(dict(label=label,argv=[str(zig),'c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55','-std=c++17','-O2','-I'+str(sdk/'framework'),'-I'+str(include),str(source),'-ldl','-o',str(payload/label)]))
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Prepare actual aarch64 Linux current adaptive/fixed controls and released baseline for user-authorized standalone MPC benchmark, with no installed plugin writes or restart.',target='MPC XL expected from historical receipt; current identity must be checked when authorized.',commands=commands,sources={str(p):sha256(p)for p in [*sources.values(),R/'experiments/adaptive-oversampling/host.cpp',recipe]},libraries={str(p):sha256(p)for p in libraries.values()},toolchain=sha256(zig),sdk_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=sdk,text=True).strip(),limits=['Host build is not device execution.','Artifact is not a plugin package or user install.','No target CPU, quality or deadline claim until execution.'])
write_json(A/'PREPARE-PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'PREPARE-PLAN.json'),commands=[],fixtures=[])
env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-global',ZIG_LOCAL_CACHE_DIR=str(T/'zig-local'))
try:
 for item in commands:
  p=subprocess.run(item['argv'],capture_output=True,text=True,env=env,timeout=120);result['commands'].append(dict(**item,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr));write_json(A/'prepare-result.json',result);assert p.returncode==0,p.stderr;print(item['label'],'built',flush=True)
 for label,source in libraries.items():shutil.copyfile(source,payload/label)
 spec=importlib.util.spec_from_file_location('fatstack_benchmark_recipe',recipe);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for rate in [44100,48000]:
  for case in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
   x,controls=module.workload(case,rate);name=case+'-'+str(rate)+'.f32';x.tofile(payload/name);result['fixtures'].append(dict(name=name,case=case,rate=rate,frames=len(x),controls=controls,sha256=sha256(payload/name)))
 result.update(status='ready_for_authorization_not_run',payload=str(payload),payload_bytes=sum(p.stat().st_size for p in payload.iterdir()),files={p.name:dict(bytes=p.stat().st_size,sha256=sha256(p))for p in sorted(payload.iterdir())if p.is_file()},target_files={p.name:subprocess.check_output(['file',str(p)],text=True).strip()for p in payload.iterdir()if not p.name.endswith('.f32')})
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'prepare-result.json',result)
print(result['status'],result['payload_bytes'],flush=True)
