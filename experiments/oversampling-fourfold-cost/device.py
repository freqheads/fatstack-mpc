"""Fatstack4x ceiling matrix: existing SDK transport and DSP Lab capture/timing/metrics."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,shlex,statistics,sys,tarfile,time,uuid
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.benchmark import paired_order,summarize_pairs
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not(A/'PLAN.json').exists()and not(A/'device.json').exists(),'Preserve previous runs'
previous=json.loads((R/'experiments/oversampling-controller-overhead/DEVICE-PLAN.json').read_text());base=Path('/private/tmp/fatstack-controller-eligibility-first/device-payload');fixed=Path('/private/tmp/fatstack-arm64-recovery/fixed-arm64-finalized.so')
paths={n:base/n for n in ['host','process-host','deadline','candidate.so','released.so',*[f['name']for f in previous['fixtures']]]};paths['fixed.so']=fixed
for name,p in paths.items():
 if name!='fixed.so':assert sha256(p)==previous['files'][name]['sha256']
accepted=json.loads((R/'experiments/oversampling-promotion-checks/arm64-recovery/benchmark-prepare.json').read_text());assert sha256(fixed)==accepted['files']['fixed.so']['sha256']
files={n:dict(bytes=p.stat().st_size,sha256=sha256(p))for n,p in paths.items()};sdkpath=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/mpc_remote.py');spec=importlib.util.spec_from_file_location('fatstack_fourfold_sdk',sdkpath);sdk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sdk;spec.loader.exec_module(sdk);remote=sdk.Remote('192.168.1.20');directory='/media/Samsung USB/VST2 Plugins/.fatstack-fourfold-benchmark-'+uuid.uuid4().hex[:12]
comparators=[dict(label='released1x',library='released.so',policy=0),dict(label='adaptive8x',library='candidate.so',policy=3),dict(label='fixed4x',library='fixed.so',policy=2)]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),authorization='User explicitly requests4x maximum oversampling CPU test following authorized temporary MPC benchmark. No install/restart/project/settings changes.',objective='Measure actual total plugin CPU for adaptive4x ceiling vs released1x; directly compare to adaptive8x and same-topology fixed4x. Do not assume half the factor means half CPU.',candidate='Current eligibility-first candidate, unchanged native384 comparison/target256 render evidence. Reuse exact existing artifacts, no rebuild.',source_commit='1f6a242f50f376e1881f76ccc694ddc8c9171047',runner=sha256(A/'device.py'),sdk_remote=sha256(sdkpath),directory=directory,files=files,payload_bytes=sum(p['bytes']for p in files.values()),fixtures=previous['fixtures'],rates=[44100,48000],callbacks=[128,511],scopes=['host','process-host'],candidate_policy=2,comparators=comparators,cold='For each fixture/callback, both scopes render released1x, candidate1x, candidate4x, candidate8x, fixed4x. Require exact cross-scope output, released1x/candidate1x identity, adaptive4/fixed4 original engineering screen.4vs8 is a descriptive difference only, not a required match or audibility metric. Wrapped schedule/input checks on each configured target for busy/quiet.',timing=dict(comparisons=96,pairs_per_comparison=4,iterations=2048,order='Existing DSP Lab alternating AB/BA pairs, every member a fresh process,3clip prewarm+64warmups. All cold qualification precedes clocks.',scope='Entire native plugin callback; historical scope includes packing/peak/mode accounting, prepacked scope process/cursor with different cache footprint. No subtraction or sample exclusions.'),bounds=dict(per_command_seconds=40,total_seconds=900),limits=['Standalone actual MPC Linux process, not MPC-app scheduling/deadline/listening acceptance.','Four retained procedural profiles; not all music, controls or automation.','Heterogeneous-core scheduling uncontrolled; no affinity/priority/governor changes.','Fixed4x comparator is current limiter-only graph, not released whole-core4x.','The installed/released plugin is unchanged; measured candidate remains experimental.'],failure_policy='Stop on loader/nonfinite/identity or matched-factor engineering failure; retain partial results. Remove only known payload files and owned temporary directory.')
write_json(A/'PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'PLAN.json'),captures=[],checks=[],timings=[],errors=[],cleanup={});created=False;start=time.monotonic()
def save():write_json(A/'device.json',result)
def command(scope,task,f,block,library,policy,iterations=1):
 args=['./'+scope,task,'./'+library,str(f['rate']),str(block),*[str(v)for v in f['controls']],str(policy),'0',str(f['frames']),str(iterations)]
 return 'cd '+shlex.quote(directory)+' && ./deadline 40 '+shlex.join(args)+' < '+shlex.quote('./'+f['name'])+'; fatstack_rc=$?; exit "$fatstack_rc"'
def capture(scope,f,b,library,policy):
 cmd=command(scope,'render',f,b,library,policy);rc,out,err=remote.run(cmd,timeout=45);row=dict(scope=scope,fixture=f['name'],block=b,library=library,policy=policy,command=cmd,returncode=rc,stderr=err,bytes=len(out),sha256=hashlib.sha256(out).hexdigest());result['captures'].append(row);assert rc==0,err;assert len(out)==f['frames']*8,'Short audio output';y=np.frombuffer(out,dtype='<f4').reshape(-1,2);row['nonfinite_words']=int((~np.isfinite(y)).sum());assert row['nonfinite_words']==0,'Nonfinite output';return y,row
try:
 info=sdk.get_info(remote);assert info.get('arch')=='aarch64'and info.get('dt.model')=='Akai Professional MPC XL';result['device']={k:info[k]for k in ['dt.model','arch','app','uname','cpu.count','cpu.part','cpu.maxkhz']};save()
 rc,out,err=remote.text('mkdir '+shlex.quote(directory));assert rc==0,err;created=True;data=io.BytesIO()
 with tarfile.open(fileobj=data,mode='w')as tar:
  for name,p in paths.items():tar.add(p,arcname=name,recursive=False)
 rc,out,err=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=data.getvalue(),timeout=45);assert rc==0,err
 rc,out,err=remote.text('cd '+shlex.quote(directory)+' && chmod 755 deadline host process-host && sha256sum '+shlex.join(list(files)));assert rc==0,err;actual={line.split(maxsplit=1)[1].lstrip('*'):line.split(maxsplit=1)[0]for line in out.splitlines()};assert actual=={n:v['sha256']for n,v in files.items()};result['transfer_verified']=True;save()
 configs=[('released.so',0),('candidate.so',0),('candidate.so',2),('candidate.so',3),('fixed.so',2)]
 for f in plan['fixtures']:
  for block in plan['callbacks']:
   ys={}
   for library,policy in configs:
    a,ra=capture('host',f,block,library,policy);b,rb=capture('process-host',f,block,library,policy);assert ra['sha256']==rb['sha256'],'Host-scope mismatch';ys[(library,policy)]=a
   exact=study.score(ys[('released.so',0)],ys[('candidate.so',0)],f['rate']);result['checks'].append(dict(check='release1x_anchor',fixture=f['name'],block=block,metrics=exact));assert exact['unequal_float_words']==0,'Candidate1x differs from release'
   quality=study.score(ys[('fixed.so',2)],ys[('candidate.so',2)],f['rate']);result['checks'].append(dict(check='adaptive4_vs_fixed4',fixture=f['name'],block=block,metrics=quality));assert quality['screen_pass'],'Adaptive4x does not preserve matched fixed4x engineering gate'
   result['checks'].append(dict(check='four_vs_eight_descriptive_only',fixture=f['name'],block=block,metrics=study.score(ys[('candidate.so',3)],ys[('candidate.so',2)],f['rate'])))
   if f['case']in ['quiet_bass','busy_transients']:
    for library,policy in [('released.so',0),('candidate.so',2),('candidate.so',3),('fixed.so',2)]:
     cmd=command('process-host','verify',f,block,library,policy,64);rc,out,err=remote.run(cmd,timeout=45);row=dict(check='wrapped_input_schedule',fixture=f['name'],block=block,library=library,policy=policy,command=cmd,returncode=rc,stderr=err);result['checks'].append(row);assert rc==0,err;row['result']=json.loads(out);assert row['result']['verified']
   save();print('cold passed',f['name'],block,flush=True)
 result['cold_status']='pass';save()
 for scope in plan['scopes']:
  for f in plan['fixtures']:
   for block in plan['callbacks']:
    for comp in comparators:
     row=dict(scope=scope,fixture=f['name'],case=f['case'],rate=f['rate'],block=block,reference=comp['label'],reference_library=comp['library'],reference_policy=comp['policy'],candidate_library='candidate.so',candidate_policy=2,pairs=[]);result['timings'].append(row)
     for order in paired_order(4):
      pair=dict(order=list(order),runs={});row['pairs'].append(pair)
      for member in order:
       assert time.monotonic()-start<900,'Bounded benchmark window expired';library,policy=('candidate.so',2)if member=='candidate'else(comp['library'],comp['policy']);cmd=command(scope,'benchmark',f,block,library,policy,2048);rc,out,err=remote.run(cmd,timeout=45);sample=dict(command=cmd,returncode=rc,stderr=err);pair['runs'][member]=sample;assert rc==0,err;sample['result']=json.loads(out)
      save()
     samples=[dict(order=p['order'],reference=p['runs']['reference']['result'],candidate=p['runs']['candidate']['result'])for p in row['pairs']];row['summary']=summarize_pairs(samples);row['median_candidate_over_reference_cpu']=statistics.median(p['candidate']['cpu_seconds']/p['reference']['cpu_seconds']for p in samples);save();print('CPU',scope,f['name'],block,comp['label'],round(row['median_candidate_over_reference_cpu'],4),flush=True)
 result['status']='complete'
except Exception as e:result['status']='failed';result['errors'].append(dict(type=type(e).__name__,message=str(e),kind=getattr(e,'kind',None)));print('STOP',result['errors'][-1],flush=True)
finally:
 if created:
  rc,out,err=remote.run('rm -f -- '+shlex.join([directory+'/'+n for n in files])+' && rmdir '+shlex.quote(directory)+' && test ! -e '+shlex.quote(directory),timeout=30);result['cleanup']=dict(removed=rc==0,returncode=rc,stderr=err)
 remote.close();result['elapsed_seconds']=time.monotonic()-start;save()
print(json.dumps(dict(status=result['status'],captures=len(result['captures']),checks=len(result['checks']),cpu_comparisons=len(result['timings']),cleanup=result['cleanup'],elapsed_seconds=result['elapsed_seconds'])),flush=True)
if result['status']!='complete':sys.exit(1)
