from pathlib import Path
import json,subprocess
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent; P=Path('/private/tmp/fatstack-swarm-065');P.mkdir(exist_ok=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(A/'test.cpp'),'-o',str(P/'test')]
subprocess.run(cmd,check=True,capture_output=True)
rows=[]
for rate,block in [(48000,37),(192000,511)]:
 for label,values in [('nonfinite',[np.nan,np.inf,-np.inf]),('hugefinite',[1e10,-1e10,1e20,-1e20,np.finfo(np.float32).max,-np.finfo(np.float32).max])]:
  x=np.zeros(8192,dtype=np.float32)
  for i,v in enumerate(values):x[1024+i*19]=v
  z=np.where(np.isfinite(x),x,0).astype(np.float32);ip=P/f'{rate}-{label}.raw';zp=P/f'{rate}-{label}-clean.raw';x.tofile(ip);z.tofile(zp)
  for ceiling in [0,1,2,3]:
   outputs={}
   for kind,name in [(0,'adaptive'),(1,'legacy'),(2,'released')]:
    ys=[]
    for source in [ip,zp]:
     op=P/f'{rate}-{label}-{ceiling}-{name}-{source.stem}.out'
     subprocess.run([str(P/'test'),str(rate),str(block),str(ceiling),str(kind),str(source),str(op)],check=True,capture_output=True)
     ys.append(np.fromfile(op,dtype=np.float32))
    y,clean=ys;outputs[name]=y
    finite=np.isfinite(y)
    rows.append(dict(rate=rate,block=block,input=label,input_sha256=sha256(ip),ceiling=2**ceiling,graph=name,nonfinite_count=int((~finite).sum()),finite_peak=float(np.max(np.abs(y[finite]))) if finite.any() else None,dirty_vs_explicit_zero_unequal_words=int(np.count_nonzero(y.view('uint32')!=clean.view('uint32')))))
   rows[-2]['legacy_vs_released_unequal_words']=int(np.count_nonzero(outputs['legacy'].view('uint32')!=outputs['released'].view('uint32')))
r=dict(worker_id='065',question='NaN/Inf and huge finite inputs: preserve explicit finite-input boundary',kind='experiment',status='implemented_and_tested',method='Worker050 actual SDK dual-graph source; worker060 raw-file full-record render pattern. Stereo identical isolated NaN/+Inf/-Inf or finite 1e10/1e20/Float max bursts, zeros before/after, Fatness/Color100 Gain+36. Fresh instance each render. Dirty compared bytewise to nonfinite-to-zero copy; hugefinite copy unchanged (identity control only). Current adaptive/legacy and actual released native wrapper. No timing.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),cmd],hashes={str(p):sha256(p) for p in [A/'test.cpp',P/'test',Path('/private/tmp/fatstack-swarm-050/src/Fatstack.cpp'),Path('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')]},scalar_results=rows,limits=['No sanitizer/hardware/CPU/perceptual qualification.','Huge finite inputs are outside ordinary audio; clean-copy equality for these is only deterministic repeatability, not a validity criterion.','Limiter-only adaptive topology does not preserve released oversampled sound.','One short burst cohort at two rate/block pairs; no parameter/rate transitions.'])
r['conclusions']={'nonfinite_input_zero_substitution_failures':sum(v['dirty_vs_explicit_zero_unequal_words']>0 for v in rows if v['input']=='nonfinite'),'hugefinite_output_nonfinite_count':sum(v['nonfinite_count'] for v in rows if v['input']=='hugefinite'),'legacy_released_nonfinite_input_unequal_words':sum(v.get('legacy_vs_released_unequal_words',0) for v in rows if v['input']=='nonfinite')}
(A/'result.json').write_text(json.dumps(r,indent=2));print(json.dumps(r['conclusions']))
