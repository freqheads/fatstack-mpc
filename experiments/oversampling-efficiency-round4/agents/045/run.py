"""Independent support-length falsification of the inherited clipper projection."""
import ctypes, datetime, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.metrics import rms, db

A=Path(__file__).resolve().parent; R=A.parents[3]; T=Path('/private/tmp/fatstack-r4-045')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling')); import run_study as study
names=['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated']
paths={n:Path('/private/tmp/fatstack-r2-085')/(n+'-capture.npy') for n in names}
inc=T/'dsp-lab/src/dsp_lab/include'
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-shared','-dynamiclib',str(A/'reference.cpp'),'-o',str(T/'reference.dylib')]
plan=dict(worker='045',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),question='Does the inherited captured-clipper projection converge as FIR support grows?',physical_domain='48000 Hz original observer streams; fixed postgain -0.1dB, captured stereo preclip values and per-frame Float knee, unity captured output gain. No upstream resynthesis. Each independent reference starts with zero FIR state.',cases=names,factor=8,supports=[128,256,512],cutoff=.49,filter='Inherited normalized Blackman sinc, taps=support*factor+1. Delay per FIR pair=support base frames; knee interpolation at n-support/2+phase/factor.',scores='Primary raw complete original stereo, no fit/trim/normalization. Secondary declared analytical support-difference padding, retaining every original frame and adding zeros. Strict existing study engineering screen; no hearing threshold.',negative_controls='Identity, half amplitude, mute, exact additional one-base-frame delay against support512 output, complete record with explicit end zero padding for delay. No fitted parameter.',limits=['Fixed factor8 controls quadrature cost; support convergence alone cannot establish factor convergence or ideal truth.','Inherited recipe shares Float softClip and shared FIR arithmetic.','Captured upstream aliases are retained.','44.1k startup and8k Color remain outside declared domain, not repaired.','Original full reset/startup/silence/automation/tails retained as captured; no new source captures.'],commands=[cmd,[sys.executable,str(A/'run.py')]])
if (A/'PLAN.json').exists(): raise RuntimeError('Fresh run required')
write_json(A/'PLAN.json',plan)
write_json(A/'LOCK.json',dict(plan=sha256(A/'PLAN.json'),runner=sha256(A/'run.py'),source=sha256(A/'reference.cpp'),inputs={n:sha256(p) for n,p in paths.items()},headers={str(p.relative_to(inc)):sha256(p) for p in sorted(inc.rglob('*.hpp'))},study_score=sha256(Path(study.__file__))))
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(T/'reference.dylib')); dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS'); fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
lib.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
cap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib'); cap.postgain.restype=ctypes.c_float
post=np.float32(cap.postgain()); rows=[]; controls=[]
def digest(v):return hashlib.sha256(v.tobytes()).hexdigest()
def score(x,y):return study.score(np.ascontiguousarray(x,np.float32),np.ascontiguousarray(y,np.float32),48000)
for name,path in paths.items():
 c=np.load(path); k=np.ascontiguousarray(c[:,2],np.float32); assert np.all(c[:,3]==1)
 ys={}; hashes={}
 with audio_workspace() as scratch:
  for support in plan['supports']:
   y=np.empty((len(c),2),np.float64)
   for channel in range(2):
    x=np.ascontiguousarray(c[:,channel]); o=np.empty(len(c));lib.reference(x,k,o,len(c),8,support,.49);y[:,channel]=o
   y=(y*post).astype(np.float32); hashes[str(support)]=digest(y);ys[support]=y
  for lo,hi in [(128,256),(256,512),(128,512)]:
   raw=score(ys[hi],ys[lo]); analytic=score(np.pad(ys[hi],((0,hi-lo),(0,0))),np.pad(ys[lo],((hi-lo,0),(0,0))))
   rows.append(dict(case=name,short_support=lo,long_support=hi,raw=raw,analytical_declared_delay=analytic))
  ref=np.pad(ys[512],((0,1),(0,0)))
  for label,y in [('identity',ref.copy()),('half',ref*.5),('mute',np.zeros_like(ref)),('delay1',np.pad(ys[512],((1,0),(0,0))))]:
   controls.append(dict(case=name,control=label,metrics=score(ref,y),output_sha256=digest(y)))
 write_json(T/(name+'-scalars.json'),dict(case=name,frames=len(c),knee_changes=int(np.count_nonzero(np.diff(k))),postgain=float(post),capture_sha256=sha256(path),output_sha256=hashes,convergence=rows[-3:],negative_controls=controls[-4:]))
 print(name,'complete',flush=True)
failures=[r for r in rows if not r['analytical_declared_delay']['screen_pass']]
unexpected=[r for r in controls if r['metrics']['screen_pass']!=(r['control']=='identity')]
result=dict(worker_id='045',status='complete_with_retained_reference_failures' if failures or unexpected else 'complete_bounded_support_convergence',plan_sha256=sha256(A/'PLAN.json'),lock_sha256=sha256(A/'LOCK.json'),commands=plan['commands'],hashes=dict(runner=sha256(A/'run.py'),source=sha256(A/'reference.cpp'),binary=sha256(T/'reference.dylib'),capture_library=sha256(Path('/private/tmp/fatstack-r2-085/capture.dylib'))),scalar_metrics=dict(convergence_comparisons=len(rows),analytical_passes=len(rows)-len(failures),negative_control_comparisons=len(controls),unexpected_negative_controls=len(unexpected)),convergence=rows,negative_controls=controls,failures=failures,unexpected_controls=unexpected,case_records={n:dict(path=str(T/(n+'-scalars.json')),sha256=sha256(T/(n+'-scalars.json'))) for n in names},limitations=plan['limits']+['No CPU clocks, listening, hardware, production, pin, network or Git operations.','No generic extension introduced: existing shared FIR/dynamics/metrics/workspace/provenance APIs composed. Private DSP Lab copied tree is not a published package upgrade.','No audio or dense output arrays retained. Complete original arrays held in memory then released per case.'])
write_json(A/'result.json',result)
print(json.dumps(result['scalar_metrics']))
