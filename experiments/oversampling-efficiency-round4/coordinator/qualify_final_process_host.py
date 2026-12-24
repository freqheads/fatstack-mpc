"""Untimed actual-operation wrap/partial qualification for final Fatstack CPU host."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
import sys,subprocess,json,datetime,hashlib,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r4-process-host-final');assert not OUT.exists();OUT.mkdir()
package=json.loads((HERE/'results/noise-package.json').read_text());assert package['status']=='complete'
plugins={'released1x':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'),'long':Path('/private/tmp/fatstack-r4-noise-package/wheel-long-adaptive-off.dylib'),'support':Path('/private/tmp/fatstack-r4-noise-package/wheel-support-adaptive-off.dylib')}
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Before final CPU clocks, verify actual prepacked operation over exact three-clip+64callback+iteration schedule against original Run.process, including wraps, partial callbacks, input immutability and full current-output words. No timing performed.','source_hashes':{p.name:sha256(p)for p in [HERE/'process_call_host_final.cpp',ROOT/'experiments/adaptive-oversampling/host.cpp',Path(__file__)]},'plugins':{n:{'path':str(p),'sha256':sha256(p)}for n,p in plugins.items()},'anchor_scope':'Released artifact is exercised only at host1x; current prototype ceilings1/2/4/8 tested.','rate':48000,'frames':16397,'blocks':[1,37,128,511],'ceilings':[1,2,4,8],'profiles':['quiet_bass','busy_transients'],'iterations':'ceil(frames/block)+7 after3complete clips and64warmcallbacks','negative_controls':['corrupt prepared input','treat partial block as full'],'limits':['16-byte starts only, no64-byte equality.','Prepacked memory/cache footprint differs; no subtraction.','Checksum may include stale suffix, is not complete-record verification.','Original performance records use prior host binary; final source/binary identities differ explicitly.','No machinewide exclusivity/MPC/listening claim.']};write_json(HERE/'final-process-host-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'final-process-host-plan.json'),'commands':[],'cases':[],'negative_controls':[]}
def command(cmd,**kw):return subprocess.run(cmd,capture_output=True,**kw)
def compile(cmd):
 p=command(cmd);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr.decode(errors='replace')});write_json(HERE/'results/final-process-host.json',result);assert p.returncode==0,p.stderr
try:
 flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I'+str(get_include())]
 compile(['clang++',*flags,str(HERE/'process_call_host_final.cpp'),'-o',str(OUT/'host')])
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for name in plan['profiles']:
  x,controls=recipe.workload(name,48000);x=x[:16397];assert len(x)==16397
  for block in plan['blocks']:
   iterations=math.ceil(len(x)/block)+7
   for ceiling in plan['ceilings']:
    for label,plugin in plugins.items():
     if label=='released1x'and ceiling!=1:continue
     args=[str(plugin),'48000',str(block),*map(str,controls),str(int(np.log2(ceiling))),'0',str(len(x)),str(iterations)]
     p=command([str(OUT/'host'),'verify',*args],input=x.tobytes());assert p.returncode==0,p.stderr;summary=json.loads(p.stdout);assert summary['verified']and not summary['timing_performed'];assert summary['wraps']>=4
     a=render_float32(['/private/tmp/fatstack-stable-island-final/host','render',*args],x);b=render_float32([str(OUT/'host'),'render',*args],x);assert np.array_equal(a.view(np.uint32),b.view(np.uint32))
     result['cases'].append({'profile':name,'block':block,'ceiling':ceiling,'plugin':label,'summary':summary,'render_exact':True,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'render_sha256':hashlib.sha256(a.tobytes()).hexdigest()})
  write_json(HERE/'results/final-process-host.json',result);print(name,len(result['cases']),flush=True)
 x,controls=recipe.workload('quiet_bass',48000);x=x[:16397]
 for name,macro,expected in [('corrupt','FATSTACK_VERIFY_CORRUPT_PREPARED','Prepared input mutated'),('partial','FATSTACK_VERIFY_IGNORE_PARTIAL','Partial-block schedule mismatch')]:
  compile(['clang++',*flags,'-D'+macro+'=1',str(HERE/'process_call_host_final.cpp'),'-o',str(OUT/name)])
  p=command([str(OUT/name),'verify',str(plugins['released1x']),'48000','128',*map(str,controls),'0','0',str(len(x)),str(math.ceil(len(x)/128)+7)],input=x.tobytes());assert p.returncode!=0 and expected.encode()in p.stderr
  result['negative_controls'].append({'name':name,'exit':p.returncode,'stderr':p.stderr.decode(errors='replace'),'stdout_bytes':len(p.stdout)})
 result['status']='complete';result['summary']={'wrapped_exact_cases':len(result['cases']),'render_exact_cases':len(result['cases']),'negative_controls_rejected':len(result['negative_controls'])};result['host_sha256']=sha256(OUT/'host')
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(HERE/'results/final-process-host.json',result)
print(result.get('summary'),flush=True)
