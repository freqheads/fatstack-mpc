"""Frozen worker088 kernel sensitivity experiment; no timing or audio files."""
from pathlib import Path
import hashlib,json,shutil,subprocess,struct
ROOT=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-088')
SHARED=Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab/src/dsp_lab/include/dsp_lab')
INC=STAGE/'private-dsp-lab/include/dsp_lab';INC.mkdir(parents=True,exist_ok=True)
hashof=lambda b:hashlib.sha256(b).hexdigest()
sources={}
for name in ['runtime_filters.hpp','runtime_smoothing.hpp']:
 src=SHARED/name;dst=INC/name;shutil.copyfile(src,dst);sources[str(src)]=hashof(src.read_bytes())
shutil.copyfile(ROOT/'probe.cpp',STAGE/'probe.cpp')
policies={'off':['-fno-fast-math','-ffp-contract=off'],'default':[]}
plan={'frames':24576,'channels':2,'seed':'0x08807101','reset_frame':12000,'tail_start':18000,'startup_silence_frames':32,'fit':'none','policies':policies,'variants':{'0':'shared sequential direct','1':'shared sequential noinline call boundary','2':'shared grouped','3':'shared explicit fused'},'sources':sources,'probe_sha256':hashof((ROOT/'probe.cpp').read_bytes()),'vendor_exclusion':'No CMSIS, SDK, Faust, Signalsmith or other vendor kernels compiled. Actual private DSP Lab headers copied byte-for-byte.'}
(ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
outputs={};commands=[];failures=[];bins={};repeats=[]
for policy,flags in policies.items():
 for variant in range(4):
  key=f'{policy}-{variant}';exe=STAGE/key
  cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',*flags,f'-DVARIANT={variant}','-I'+str(INC.parent),str(STAGE/'probe.cpp'),'-o',str(exe)]
  p=subprocess.run(cmd,capture_output=True);commands.append({'argv':cmd,'returncode':p.returncode,'stdout':p.stdout.decode(),'stderr':p.stderr.decode()})
  if p.returncode:failures.append(key);continue
  bins[key]=hashof(exe.read_bytes())
  a=subprocess.run([str(exe)],capture_output=True,check=True).stdout
  b=subprocess.run([str(exe)],capture_output=True,check=True).stdout
  outputs[key]=a;repeats.append({'key':key,'exact':a==b,'bytes':len(a),'sha256':hashof(a)})
def compare(a,b):
 aa=outputs[a];bb=outputs[b]
 wa=struct.unpack('<'+'I'*(len(aa)//4),aa);wb=struct.unpack('<'+'I'*(len(bb)//4),bb)
 fa=struct.unpack('<'+'f'*(len(aa)//4),aa);fb=struct.unpack('<'+'f'*(len(bb)//4),bb)
 dif=[i for i,(x,y) in enumerate(zip(wa,wb)) if x!=y]
 return {'a':a,'b':b,'words':len(wa),'mismatches':len(dif),'first_word':dif[0] if dif else None,'first_frame':dif[0]//2 if dif else None,'max_abs_error':max(abs(x-y) for x,y in zip(fa,fb)),'sha256_a':hashof(aa),'sha256_b':hashof(bb)}
checks=[]
for policy in policies:
 for v in [1,2,3]:
  if f'{policy}-0' in outputs and f'{policy}-{v}' in outputs:checks.append(compare(f'{policy}-0',f'{policy}-{v}'))
for v in range(4):
 if f'off-{v}' in outputs and f'default-{v}' in outputs:checks.append(compare(f'off-{v}',f'default-{v}'))
r={'worker_id':'088','status':'complete','objective':'Same-policy negative sensitivity control distinct from basic contraction audit: call boundary, grouping and explicit fused versus implicit arithmetic on complete tiny-consumer records.','plan_sha256':hashof((ROOT/'plan.json').read_bytes()),'source_hashes':sources,'compiler':subprocess.run(['clang++','--version'],capture_output=True,text=True).stdout,'commands':commands,'binaries':bins,'repeat_controls':repeats,'comparisons':checks,'build_failures':failures,'limits':['Kernel and tiny consumer only; not complete FATSTACK plugin or corrected CMSIS parity.','No CPU timings, hardware, listening, latency or fidelity claim.','Original round3 failure witnesses not rerendered; remain unresolved.','No new generic API: existing shared biquadValue and smooth reused unchanged; no extension patch needed.','All complete interleaved records scored in memory; no output corpus retained.','Native compiler default means this host clang default, not MPC SDK target execution.'],'jobs_running':False}
(ROOT/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({'repeats':repeats,'comparisons':checks,'build_failures':failures},indent=2))
