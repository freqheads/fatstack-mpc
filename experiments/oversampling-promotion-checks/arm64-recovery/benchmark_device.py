"""User-authorized Fatstack matrix, composing SDK transport and DSP Lab metrics/timing summaries."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,shlex,sys,tarfile,time,uuid
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.benchmark import paired_order,summarize_pairs
A=Path(__file__).resolve().parent;R=A.parents[2]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not(A/'BENCHMARK-PLAN.json').exists()and not(A/'benchmark-result.json').exists(),'Preserve prior device attempts'
prepared=json.loads((A/'benchmark-prepare.json').read_text());payload=Path(prepared['payload'])
for name,item in prepared['files'].items():assert sha256(payload/name)==item['sha256']
sdkpath=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/mpc_remote.py')
spec=importlib.util.spec_from_file_location('fatstack_authorized_sdk_remote',sdkpath);sdk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sdk;spec.loader.exec_module(sdk)
identity=json.loads((A.parent/'device-benchmark/device-preflight.json').read_text());assert sha256(sdkpath)==identity['sdk_remote_sha256']
remote_dir='/media/Samsung USB/VST2 Plugins/.fatstack-adaptive-benchmark-'+uuid.uuid4().hex[:12]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),ssh_status_amendment='Previous timeout selftest had SSH signal-exit ambiguity; retain a shell wait/status step to return child status explicitly. Payload unchanged, earlier failure and successful cleanup preserved.',amendment='Initial attempt stopped before upload because timeout utility absent. Add5016-byte tested shared POSIX launcher only; benchmark binaries and inputs unchanged. On-device alarm expiry must pass before loading.',target_finalization_fix='Root cause and fix verified by minimal target callback counter and actual clean1x/8x process exits. Only added shared finalizer at link, no audio object/flag change.',authorization='User: Please fix the blocker and continue, following explicit temporary MPC benchmark authorization. Playback requested stopped; no install/restart/project/settings/firmware/affinity/governor/priority changes.',host='192.168.1.20',remote_directory=remote_dir,prepared_sha256=sha256(A/'benchmark-prepare.json'),preflight_sha256=sha256(A.parent/'device-benchmark/device-preflight.json'),runner_sha256=sha256(A/'benchmark_device.py'),sdk_remote_sha256=sha256(sdkpath),files=prepared['files'],fixtures=prepared['fixtures'],rates=[44100,48000],blocks=[128,511],scopes=['host','process-host'],cold='Every fixture/block: both host render outputs exact within each library/mode; current adaptive/fixed1x exact to release1x; adaptive8x vs current fixed8x passes unchanged study engineering screen. Process-host verify selected busy/quiet material for all three libraries,64timed-loop equivalent callbacks after3clip+64warmups.',timing=dict(iterations=2048,pairs=4,comparisons=['adaptive8x/released1x','adaptive8x/currentfixed8x'],order='Existing DSP Lab paired_order4 per comparison; members fresh processes; all cold checks finish before any CPU clocks.',scope='Total native wrapper process work. Historical host includes input packing/peak/mode counts; prepacked scope includes process call/cursor, different cache footprint; no overhead subtraction.',budget='Approximately2x released1x accepted first-pass objective, not a hard threshold or guaranteed result.'),bounds=dict(per_command_seconds=45,total_run_seconds=600),failure_policy='Stop on any loader/finite/identity/engineering/timeout failure; retain partial results. No selective retries or failed-case exclusions.',cleanup='Delete only manifest-listed payload files from newly created owned directory, then rmdir. No installed plugin mutation.',limits=['Standalone Linux process, not MPC app audio thread or listening.','SDK-default wrapper contraction; reused frozen target CMSIS objects.','Uncontrolled heterogeneous-core scheduling, no CPU pinning/governor changes. Four pairs are not worst-case deadlines.','No broad syscall/system-file access; SDK helper used solely for approved identity, transfer, checksum, bounded benchmark and cleanup.'])
write_json(A/'BENCHMARK-PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'BENCHMARK-PLAN.json'),directory=remote_dir,device=identity['device'],transfer={},captures=[],verifications=[],timings=[],errors=[],cleanup=dict(attempted=False,removed=False))
write_json(A/'benchmark-result.json',result)
remote=sdk.Remote(plan['host']);created=False;started=time.monotonic()
def save():write_json(A/'benchmark-result.json',result)
def command(host,task,fixture,block,library,policy,iterations=1):
 argv=['./'+host,task,'./'+library,str(fixture['rate']),str(block),*[str(x)for x in fixture['controls']],str(policy),'0',str(fixture['frames']),str(iterations)]
 return 'cd '+shlex.quote(remote_dir)+' && ./deadline 40 '+shlex.join(argv)+' < '+shlex.quote('./'+fixture['name'])+'; fatstack_rc=$?; exit "$fatstack_rc"'
def capture(host,fixture,block,library,policy):
 cmd=command(host,'render',fixture,block,library,policy);rc,raw,err=remote.run(cmd,timeout=45)
 row=dict(scope=host,fixture=fixture['name'],block=block,library=library,policy=policy,command=cmd,returncode=rc,stderr=err,bytes=len(raw));result['captures'].append(row)
 assert rc==0,err
 assert len(raw)==fixture['frames']*8,'Wrong output byte count'
 y=np.frombuffer(raw,dtype='<f4').reshape(-1,2);row.update(sha256=hashlib.sha256(raw).hexdigest(),finite_words=int(np.isfinite(y).sum()),nonfinite_words=int((~np.isfinite(y)).sum()))
 assert np.isfinite(y).all(),'Nonfinite target output';return y
try:
 current=sdk.get_info(remote);assert current.get('arch')=='aarch64'and current.get('dt.model')==identity['device']['dt.model'],'Device changed'
 rc,out,err=remote.text('command -v sha256sum && test -d '+shlex.quote('/media/Samsung USB/VST2 Plugins'));assert rc==0,err
 # SDK transport already supplies the SSH/quoting/authentication implementation.
 rc,out,err=remote.text('mkdir '+shlex.quote(remote_dir));assert rc==0,err;created=True
 memory=io.BytesIO()
 with tarfile.open(fileobj=memory,mode='w')as archive:
  for name in prepared['files']:archive.add(payload/name,arcname=name,recursive=False)
 rc,out,err=remote.run('tar -xf - -C '+shlex.quote(remote_dir),stdin=memory.getvalue(),timeout=45);assert rc==0,err
 checks='cd '+shlex.quote(remote_dir)+' && chmod 755 host process-host deadline && sha256sum '+shlex.join(list(prepared['files']))
 rc,out,err=remote.text(checks);assert rc==0,err
 actual={}
 for line in out.splitlines():
  digest,name=line.split(maxsplit=1);actual[name.lstrip('*')]=digest
 assert actual=={n:v['sha256']for n,v in prepared['files'].items()},'Transferred payload differs'
 result['transfer']=dict(verified_files=len(actual),verified_bytes=prepared['payload_bytes'],sha256=actual);save();print('transfer verified',len(actual),'files',flush=True)
 deadline_start=time.monotonic();rc,out,err=remote.run('cd '+shlex.quote(remote_dir)+' && ./deadline 1 /bin/sleep 5; fatstack_rc=$?; printf \'deadline-status=%s\\n\' "$fatstack_rc"; exit "$fatstack_rc"',timeout=6)
 result['deadline_selftest']=dict(returncode=rc,stdout=out.decode('utf-8','replace'),stderr=err,elapsed_seconds=time.monotonic()-deadline_start,expected_returncode=142)
 save();assert rc==142 and result['deadline_selftest']['elapsed_seconds']<4,'Deadline did not terminate trusted target process'
 print('on-device deadline expiry verified',flush=True)

 # Whole-output qualification before timing. Arrays survive one cell only.
 for fixture in prepared['fixtures']:
  for block in plan['blocks']:
   outputs={}
   for library,policies in [('released.so',[0]),('adaptive.so',[0,3]),('fixed.so',[0,3])]:
    for policy in policies:
     a=capture('host',fixture,block,library,policy);b=capture('process-host',fixture,block,library,policy)
     assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),'Host process-boundary render mismatch'
     outputs[(library,policy)]=a
   for library in ['adaptive.so','fixed.so']:
    parity=study.score(outputs[('released.so',0)],outputs[(library,0)],fixture['rate']);result['verifications'].append(dict(check='released1x_word_parity',fixture=fixture['name'],block=block,library=library,metrics=parity));assert parity['unequal_float_words']==0,'Current1x differs from released1x'
   quality=study.score(outputs[('fixed.so',3)],outputs[('adaptive.so',3)],fixture['rate']);result['verifications'].append(dict(check='adaptive8_fixed8_engineering',fixture=fixture['name'],block=block,metrics=quality));assert quality['screen_pass'],'Adaptive8x target output failed fixed8x engineering screen'
   if fixture['case']in ['busy_transients','quiet_bass']:
    for library,policy in [('released.so',0),('adaptive.so',3),('fixed.so',3)]:
     cmd=command('process-host','verify',fixture,block,library,policy,64);rc,out,err=remote.run(cmd,timeout=45);row=dict(check='prepacked_wrap_partial_input',fixture=fixture['name'],block=block,library=library,command=cmd,returncode=rc,stderr=err);result['verifications'].append(row);assert rc==0,err;row['result']=json.loads(out);assert row['result']['verified']
   save();print('cold checks passed',fixture['name'],block,flush=True)
   assert time.monotonic()-started<plan['bounds']['total_run_seconds'],'Device window expired before clocks'
 result['cold_status']='pass';save();print('all cold checks passed; beginning paired clocks',flush=True)
 for scope in plan['scopes']:
  for fixture in prepared['fixtures']:
   for block in plan['blocks']:
    for reference,reference_policy in [('released.so',0),('fixed.so',3)]:
     row=dict(scope=scope,fixture=fixture['name'],rate=fixture['rate'],case=fixture['case'],block=block,reference=reference,reference_policy=reference_policy,candidate='adaptive.so',candidate_policy=3,pairs=[]);result['timings'].append(row)
     for order in paired_order(plan['timing']['pairs']):
      pair=dict(order=list(order),runs={});row['pairs'].append(pair)
      for member in order:
       assert time.monotonic()-started<plan['bounds']['total_run_seconds'],'Device benchmark window expired'
       library,policy=('adaptive.so',3)if member=='candidate'else(reference,reference_policy)
       cmd=command(scope,'benchmark',fixture,block,library,policy,plan['timing']['iterations']);rc,out,err=remote.run(cmd,timeout=45);run=dict(command=cmd,returncode=rc,stderr=err);pair['runs'][member]=run;assert rc==0,err;run['result']=json.loads(out);assert run['result']['cpu_seconds']>0
      save()
     # Keep original DSP Lab summary convention alongside all raw AB/BA members.
     cpu=[dict(order=p['order'],reference=p['runs']['reference']['result'],candidate=p['runs']['candidate']['result'])for p in row['pairs']]
     row['cpu_summary']=summarize_pairs(cpu);row['median_candidate_over_reference_cpu']=float(np.median([v['candidate']['cpu_seconds']/v['reference']['cpu_seconds']for v in cpu]));save();print('timing',scope,fixture['name'],block,reference,round(row['median_candidate_over_reference_cpu'],4),flush=True)
 result['status']='complete';result['elapsed_seconds']=time.monotonic()-started
except Exception as exc:
 result['status']='failed';result['errors'].append(dict(type=type(exc).__name__,message=str(exc),kind=getattr(exc,'kind',None),detail=getattr(exc,'detail',None)));save();print('STOP',type(exc).__name__,str(exc),flush=True)
finally:
 if created:
  result['cleanup']['attempted']=True
  try:
   assert remote_dir.startswith('/media/Samsung USB/VST2 Plugins/.fatstack-adaptive-benchmark-')and'/'not in remote_dir.rsplit('/',1)[-1]
   paths=[remote_dir+'/'+n for n in prepared['files']];cleanup='rm -f -- '+shlex.join(paths)+' && rmdir '+shlex.quote(remote_dir)+' && test ! -e '+shlex.quote(remote_dir)
   rc,out,err=remote.run(cleanup,timeout=30);result['cleanup'].update(returncode=rc,stderr=err,removed=rc==0)
  except Exception as cleanup_error:result['cleanup']['error']=str(cleanup_error)
 remote.close();result['elapsed_seconds']=time.monotonic()-started;save()
print(json.dumps(dict(status=result['status'],captures=len(result['captures']),verifications=len(result['verifications']),timing_comparisons=len(result['timings']),cleanup=result['cleanup'],elapsed_seconds=result['elapsed_seconds'])),flush=True)
if result['status']!='complete':sys.exit(1)
