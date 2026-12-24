"""Authorized bounded lifecycle localization on MPC using existing SDK transport."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,shlex,sys,tarfile,time,uuid
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;build=json.loads((A/'diagnostic-build.json').read_text());payload=Path(build['payload']);assert not(A/'DIAGNOSTIC-RUN-PLAN.json').exists()
for name,item in build['files'].items():assert sha256(payload/name)==item['sha256']
p=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/mpc_remote.py');spec=importlib.util.spec_from_file_location('fatstack_recovery_sdk_remote',p);sdk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sdk;spec.loader.exec_module(sdk);remote=sdk.Remote('192.168.1.20');directory='/media/Samsung USB/VST2 Plugins/.fatstack-adaptive-recovery-'+uuid.uuid4().hex[:12]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),authorization='User: Please fix the blocker and continue. Existing explicit temporary-device benchmark exception retained, no install/restart.',directory=directory,build_sha256=sha256(A/'diagnostic-build.json'),runner_sha256=sha256(A/'diagnose_device.py'),files=build['files'],cases=['released.so selected1x','adaptive.so selected1x'],scope='Same frozen44100/128 quiet-bass input and libraries, diagnostic host adds stderr lifecycle boundaries and explicit stdout flush only. Stop after candidate failure, no CPU clocks.',cleanup='Known payload files only, then owned directory.')
write_json(A/'DIAGNOSTIC-RUN-PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'DIAGNOSTIC-RUN-PLAN.json'),cases=[],cleanup={});created=False
try:
 info=sdk.get_info(remote);assert info.get('arch')=='aarch64'and info.get('dt.model')=='Akai Professional MPC XL';result['device']={k:info[k]for k in ['dt.model','arch','app']}
 rc,out,err=remote.text('mkdir '+shlex.quote(directory));assert rc==0,err;created=True
 data=io.BytesIO()
 with tarfile.open(fileobj=data,mode='w')as tar:
  for name in build['files']:tar.add(payload/name,arcname=name,recursive=False)
 rc,out,err=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=data.getvalue(),timeout=40);assert rc==0,err
 rc,out,err=remote.text('cd '+shlex.quote(directory)+' && chmod 755 deadline diagnostic-host && sha256sum '+shlex.join(list(build['files'])));assert rc==0,err
 actual={line.split(maxsplit=1)[1].lstrip('*'):line.split(maxsplit=1)[0]for line in out.splitlines()};assert actual=={n:v['sha256']for n,v in build['files'].items()};result['transfer_verified']=True
 for library in ['released.so','adaptive.so']:
  cmd='cd '+shlex.quote(directory)+' && ./deadline 20 ./diagnostic-host render ./'+library+' 44100 128 30 20 -6 0 0 66163 1 < ./quiet_bass-44100.f32; fatstack_rc=$?; exit "$fatstack_rc"'
  rc,raw,err=remote.run(cmd,timeout=25);row=dict(library=library,command=cmd,returncode=rc,stderr=err,output_bytes=len(raw),output_sha256=hashlib.sha256(raw).hexdigest(),complete_output=len(raw)==66163*8)
  if row['complete_output']:row['nonfinite_words']=int((~np.isfinite(np.frombuffer(raw,dtype='<f4'))).sum())
  result['cases'].append(row);write_json(A/'diagnostic-run.json',result);print(json.dumps(row),flush=True)
  if rc!=0:break
 result['status']='diagnostic_complete'
except Exception as e:result['status']='failed';result['error']=dict(type=type(e).__name__,message=str(e),kind=getattr(e,'kind',None));raise
finally:
 if created:
  rc,out,err=remote.run('rm -f -- '+shlex.join([directory+'/'+n for n in build['files']])+' && rmdir '+shlex.quote(directory)+' && test ! -e '+shlex.quote(directory),timeout=20);result['cleanup']=dict(removed=rc==0,returncode=rc,stderr=err)
 remote.close();write_json(A/'diagnostic-run.json',result)
