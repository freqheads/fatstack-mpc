"""Actual MPC minimal finalizer negative/positive controls and repaired-library close/exit."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,os,shlex,sys,tarfile,uuid
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-arm64-recovery');P=T/'verification-payload';assert not P.exists()and not(A/'FIX-RUN-PLAN.json').exists();P.mkdir()
paths={'deadline':Path('/private/tmp/fatstack-promotion-device-benchmark/payload-with-deadline/deadline'),'diagnostic-host':T/'payload/diagnostic-host','finalizer-probe':T/'finalizer-probe','probe-broken.so':T/'probe-broken.so','probe-finalized.so':T/'probe-finalized.so','adaptive.so':T/'adaptive-arm64-finalized.so','released.so':T/'payload/released.so','quiet_bass-44100.f32':T/'payload/quiet_bass-44100.f32'}
for name,p in paths.items():os.link(p,P/name)
files={n:sha256(p)for n,p in paths.items()};build=json.loads((A/'fix-build.json').read_text());assert build['status']=='built_for_target_validation'
sdkpath=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/tools/mpc_remote.py');spec=importlib.util.spec_from_file_location('fatstack_finalizer_sdk',sdkpath);sdk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sdk;spec.loader.exec_module(sdk);remote=sdk.Remote('192.168.1.20');directory='/media/Samsung USB/VST2 Plugins/.fatstack-adaptive-recovery-'+uuid.uuid4().hex[:12]
write_json(A/'FIX-RUN-PLAN.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),authorization='User: Please fix the blocker and continue; temporary diagnostics/benchmark only, no install/restart.',directory=directory,files=files,runner=sha256(A/'verify_fix_device.py'),build=sha256(A/'fix-build.json'),expected='Minimal old link reports counter0 after dlclose and exits23 test-only; repaired link reports1..4 and exits normally0. Repaired actual selected1x output exact to release and clean normal unload/exit0. Then bounded actual8x render must complete finite and clean exit. No ignored dlclose/_Exit workaround in actual plugin/host.'))
result=dict(status='running',cases=[],cleanup={});created=False
try:
 info=sdk.get_info(remote);assert info.get('arch')=='aarch64'and info.get('dt.model')=='Akai Professional MPC XL'
 rc,out,err=remote.text('mkdir '+shlex.quote(directory));assert rc==0,err;created=True;data=io.BytesIO()
 with tarfile.open(fileobj=data,mode='w')as tar:
  for name in files:tar.add(P/name,arcname=name,recursive=False)
 rc,out,err=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=data.getvalue(),timeout=40);assert rc==0,err
 rc,out,err=remote.text('cd '+shlex.quote(directory)+' && chmod 755 deadline diagnostic-host finalizer-probe && sha256sum '+shlex.join(list(files)));assert rc==0,err;actual={line.split(maxsplit=1)[1].lstrip('*'):line.split(maxsplit=1)[0]for line in out.splitlines()};assert actual==files
 for name,expected in [('probe-broken.so',23),('probe-finalized.so',0)]:
  cmd='cd '+shlex.quote(directory)+' && ./deadline 10 ./finalizer-probe ./'+name+'; fatstack_rc=$?; exit "$fatstack_rc"';rc,out,err=remote.run(cmd,timeout=15);row=dict(kind='minimal_crt_probe',library=name,command=cmd,returncode=rc,stdout=out.decode(errors='replace'),stderr=err,expected=expected);result['cases'].append(row);write_json(A/'fix-run.json',result);print(json.dumps(row),flush=True);assert rc==expected
 expected_sha=None
 for library,policy in [('released.so',0),('adaptive.so',0),('adaptive.so',3)]:
  cmd='cd '+shlex.quote(directory)+' && ./deadline 20 ./diagnostic-host render ./'+library+' 44100 128 30 20 -6 '+str(policy)+' 0 66163 1 < ./quiet_bass-44100.f32; fatstack_rc=$?; exit "$fatstack_rc"';rc,out,err=remote.run(cmd,timeout=25);row=dict(kind='actual_plugin',library=library,policy=policy,command=cmd,returncode=rc,stderr=err,bytes=len(out),sha256=hashlib.sha256(out).hexdigest());result['cases'].append(row);assert rc==0,err;assert len(out)==66163*8;row['nonfinite_words']=int((~np.isfinite(np.frombuffer(out,dtype='<f4'))).sum());assert row['nonfinite_words']==0;assert'DIAG destructor_done'in err
  if library=='released.so':expected_sha=row['sha256']
  elif policy==0:assert row['sha256']==expected_sha,'Selected1x changed output'
  write_json(A/'fix-run.json',result);print(library,policy,'clean exit; sha256',row['sha256'],flush=True)
 result['status']='target_finalizer_cause_and_fix_verified'
except Exception as e:result['status']='failed';result['error']=dict(type=type(e).__name__,message=str(e));raise
finally:
 if created:
  rc,out,err=remote.run('rm -f -- '+shlex.join([directory+'/'+n for n in files])+' && rmdir '+shlex.quote(directory)+' && test ! -e '+shlex.quote(directory),timeout=20);result['cleanup']=dict(removed=rc==0,returncode=rc,stderr=err)
 remote.close();write_json(A/'fix-run.json',result)
