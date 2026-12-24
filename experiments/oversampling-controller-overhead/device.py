"""Bounded exact-output hardware panel then prospective48k CPU pilot."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,os,shlex,statistics,sys,tarfile,time,uuid
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.benchmark import paired_order,summarize_pairs
A=Path(__file__).resolve().parent;R=A.parents[1];T=Path('/private/tmp/fatstack-controller-eligibility-first');P=T/'device-payload';assert not P.exists()and not(A/'DEVICE-PLAN.json').exists();P.mkdir()
parent=json.loads((R/'experiments/oversampling-promotion-checks/arm64-recovery/benchmark-prepare.json').read_text());target=json.loads((A/'target-build.json').read_text());assert target['status']=='built_targets'
for name in ['host','process-host','deadline','released.so',*[f['name']for f in parent['fixtures']]]:os.link(Path(parent['payload'])/name,P/name)
os.link(Path(parent['payload'])/'adaptive.so',P/'parent.so');os.link(Path(target['libraries']['arm64']['path']),P/'candidate.so')
files={p.name:dict(bytes=p.stat().st_size,sha256=sha256(p))for p in P.iterdir()};sdkpath=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/mpc_remote.py');spec=importlib.util.spec_from_file_location('fatstack_overhead_sdk',sdkpath);sdk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sdk;spec.loader.exec_module(sdk);remote=sdk.Remote('192.168.1.20');directory='/media/Samsung USB/VST2 Plugins/.fatstack-controller-benchmark-'+uuid.uuid4().hex[:12]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),authorization='User requests continued improvement following explicitly authorized temporary MPC benchmark. No installed plugin/app/project/settings changes.',objective='Test eligibility-first short circuit against accepted parent. No audio/decision change permitted; assess total plugin CPU, not isolated guard throughput.',directory=directory,runner=sha256(A/'device.py'),target_build=sha256(A/'target-build.json'),native_validation=sha256(A/'validation.json'),files=files,fixtures=parent['fixtures'],cold='Both scopes; all8fixtures x2callbacks x4ceilings x2libraries=256renders. Require complete finite output, parent/candidate word identity and cross-scope identity. Wrapped schedule/input verification for busy/quiet cases.',timing=dict(rate=48000,scopes=['host','process-host'],callbacks=[128,511],profiles=['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],references=['parent.so','released.so'],candidate='candidate.so at8x ceiling',pairs=4,iterations=2048,comparison_count=32,scope='Total native plugin callback. Historical and prepacked boundaries separate; no overhead subtraction.',acceptance='Engineering word preservation is hard gate. Retain every paired CPU sample; improvement is descriptive, not a significance or hearing threshold.'),limits='48k CPU pilot only, not full44.1k CPU rerun or app scheduling/listening/ARM32 execution. No CPU affinity/governor/priority changes.',bounds=dict(total_seconds=600,command_seconds=40),cleanup='Only known payload files from owned temporary folder.')
write_json(A/'DEVICE-PLAN.json',plan);result=dict(status='running',directory=directory,captures=[],wrap_checks=[],timings=[],cleanup={},errors=[]);created=False;start=time.monotonic()
def save():write_json(A/'device.json',result)
def command(scope,task,f,b,lib,policy,it=1):
 args=['./'+scope,task,'./'+lib,str(f['rate']),str(b),*[str(v)for v in f['controls']],str(policy),'0',str(f['frames']),str(it)]
 return 'cd '+shlex.quote(directory)+' && ./deadline 40 '+shlex.join(args)+' < '+shlex.quote('./'+f['name'])+'; fatstack_rc=$?; exit "$fatstack_rc"'
def capture(scope,f,b,lib,policy):
 cmd=command(scope,'render',f,b,lib,policy);rc,out,err=remote.run(cmd,timeout=45);row=dict(scope=scope,fixture=f['name'],block=b,library=lib,policy=policy,command=cmd,returncode=rc,stderr=err,bytes=len(out),sha256=hashlib.sha256(out).hexdigest());result['captures'].append(row);assert rc==0,err;assert len(out)==8*f['frames'];y=np.frombuffer(out,dtype='<f4');row['nonfinite_words']=int((~np.isfinite(y)).sum());assert not row['nonfinite_words'];return row
try:
 info=sdk.get_info(remote);assert info.get('arch')=='aarch64'and info.get('dt.model')=='Akai Professional MPC XL';result['device']={k:info[k]for k in ['dt.model','arch','app','uname']}
 rc,out,err=remote.text('mkdir '+shlex.quote(directory));assert rc==0,err;created=True;data=io.BytesIO()
 with tarfile.open(fileobj=data,mode='w')as tar:
  for name in files:tar.add(P/name,arcname=name,recursive=False)
 rc,out,err=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=data.getvalue(),timeout=40);assert rc==0,err
 rc,out,err=remote.text('cd '+shlex.quote(directory)+' && chmod 755 deadline host process-host && sha256sum '+shlex.join(list(files)));assert rc==0,err;actual={line.split(maxsplit=1)[1].lstrip('*'):line.split(maxsplit=1)[0]for line in out.splitlines()};assert actual=={n:v['sha256']for n,v in files.items()};result['transfer_verified']=True
 for f in parent['fixtures']:
  for block in [128,511]:
   for policy in range(4):
    hashes=[]
    for scope in ['host','process-host']:
     for lib in ['parent.so','candidate.so']:hashes.append(capture(scope,f,block,lib,policy)['sha256'])
    assert len(set(hashes))==1,'Parent/candidate or cross-host output word mismatch'
   if f['case']in ['busy_transients','quiet_bass']:
    for lib in ['parent.so','candidate.so']:
     cmd=command('process-host','verify',f,block,lib,3,64);rc,out,err=remote.run(cmd,timeout=45);row=dict(fixture=f['name'],block=block,library=lib,command=cmd,returncode=rc,stderr=err);result['wrap_checks'].append(row);assert rc==0,err;row['result']=json.loads(out);assert row['result']['verified']
   save();print('exact target',f['name'],block,flush=True)
 result['cold_status']='pass';save()
 for scope in plan['timing']['scopes']:
  for f in parent['fixtures']:
   if f['rate']!=48000:continue
   for block in [128,511]:
    for reference in ['parent.so','released.so']:
     row=dict(scope=scope,fixture=f['name'],case=f['case'],block=block,reference=reference,pairs=[]);result['timings'].append(row)
     for order in paired_order(4):
      pair=dict(order=list(order),runs={});row['pairs'].append(pair)
      for member in order:
       assert time.monotonic()-start<600,'Bounded device window expired';lib='candidate.so'if member=='candidate'else reference;policy=0 if lib=='released.so'else 3;cmd=command(scope,'benchmark',f,block,lib,policy,2048);rc,out,err=remote.run(cmd,timeout=45);pair['runs'][member]=dict(command=cmd,returncode=rc,stderr=err);assert rc==0,err;pair['runs'][member]['result']=json.loads(out)
      save()
     samples=[dict(order=p['order'],reference=p['runs']['reference']['result'],candidate=p['runs']['candidate']['result'])for p in row['pairs']];row['summary']=summarize_pairs(samples);row['median_candidate_over_reference_cpu']=statistics.median(p['candidate']['cpu_seconds']/p['reference']['cpu_seconds']for p in samples);save();print(scope,f['case'],block,reference,row['median_candidate_over_reference_cpu'],flush=True)
 result['status']='complete'
except Exception as e:result['status']='failed';result['errors'].append(dict(type=type(e).__name__,message=str(e),kind=getattr(e,'kind',None)));print('STOP',result['errors'][-1],flush=True)
finally:
 if created:
  rc,out,err=remote.run('rm -f -- '+shlex.join([directory+'/'+n for n in files])+' && rmdir '+shlex.quote(directory)+' && test ! -e '+shlex.quote(directory),timeout=20);result['cleanup']=dict(removed=rc==0,returncode=rc,stderr=err)
 remote.close();result['elapsed_seconds']=time.monotonic()-start;save()
print(result['status'],len(result['captures']),len(result['timings']),result['cleanup'],flush=True)
if result['status']!='complete':sys.exit(1)
