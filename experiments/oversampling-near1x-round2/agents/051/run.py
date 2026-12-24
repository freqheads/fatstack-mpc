from pathlib import Path
import ctypes, subprocess, json
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-051');I=P/'dsp-lab/src/dsp_lab/include';I.mkdir(parents=True,exist_ok=True);(P/'dsp-lab/tests/cpp').mkdir(parents=True,exist_ok=True)
# Reconstruct the private proposal; shared checkout and installed pin stay unchanged.
if not (I/'dsp_lab/runtime_knee_interval.hpp').exists():
 subprocess.run(['patch','-p1','-i',str(A/'dsp-lab.patch')],cwd=P/'dsp-lab',check=True)
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I),'-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include())]
commands=[flags+['-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')],flags+[str(P/'dsp-lab/tests/cpp/knee_interval.cpp'),'-o',str(P/'contracts')],flags+['-fsanitize=address,undefined',str(P/'dsp-lab/tests/cpp/knee_interval.cpp'),'-o',str(P/'contracts-san')]]
for command in commands:subprocess.run(command,check=True,capture_output=True)
for name in ['contracts','contracts-san']:subprocess.run([str(P/name)],check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');dll.run.argtypes=[fp,fp,ctypes.c_int,ctypes.c_int,dp]
records=[]
# Whole saved actual control automation observer stream; do not trim events/tails.
actual=np.load('/private/tmp/fatstack-r2-085/automated-capture.npy')
for c in [0,1]:records.append((f'actual_automated_channel{c}',actual[:,c].astype(np.float32),actual[:,2].astype(np.float32)))
n=8192;t=np.arange(n)
for name,first,last in [('falling_knee',.99,.1),('rising_knee',.1,.99)]:
 k=np.full(n,first,np.float32);k[2048:4096]=np.linspace(first,last,2048).astype(np.float32);k[4096:]=last
 x=np.zeros(n,np.float32);x[1024:6144]=(.98+.004*np.sin(.31*t[1024:6144])).astype(np.float32);records.append((name,x,k))
step=np.full(n,.99,np.float32);step[2051:]=.1;records.append(('abrupt_knee_step',np.full(n,.98,np.float32),step))
records.append(('near_domain_dynamic',np.full(n,.91,np.float32),(.90+.01*np.sin(.02*t)).astype(np.float32)))
rows=[];raw={}
for name,x,k in records:
 for f in [2,4,8]:
  out=np.empty((len(x)*f,8),np.float64);dll.run(x,k,len(x),f,out);z,b,stale,exact,poly,knee,v,span=out.T
  eligible=b<=.25;negative=stale<=.25;error=np.abs(poly-exact)
  rows.append({'name':name,'factor':f,'samples':len(z),'eligible':int(eligible.sum()),'bound_violations':int((z>b).sum()),'eligible_domain_violations':int((eligible&(z>.25)).sum()),'stale_first_knee_false_safe':int((negative&(z>.25)).sum()),'eligible_max_curve_error':float(error[eligible].max(initial=0)),'stale_false_safe_max_curve_error':float(error[negative&(z>.25)].max(initial=0)),'input_sha256':__import__('hashlib').sha256(x.tobytes()+k.tobytes()).hexdigest()})
  raw[name+str(f)]=out
np.savez(P/'complete-records.npz',**raw)
result={'worker_id':'051','question':'Automation-aware knee intervals for local tanh approximation','kind':'experiment','status':'isolated_bound_and_counterexamples_tested','method':'Native Apple ARM64 strict Float/FMA actual softClip with001 shared Float interpolator; actual085 complete automated limiter streams and frozen synthetic knee ramps. Original double phase-knee interpolation preserved. Conservative rectangular interval spans ALL metadata in each64-base-frame chunk. Local degree7 Taylor permitted only if full argument interval <=.25; stale first-knee control retained. No output fitting or sample deletion.','commands':commands+[[str(P/'contracts')],[str(P/'contracts-san')]],'scalar_results':{'records':len(rows),'bound_violations':sum(r['bound_violations'] for r in rows),'eligible_domain_violations':sum(r['eligible_domain_violations'] for r in rows),'stale_false_safe_samples':sum(r['stale_first_knee_false_safe'] for r in rows),'eligible_samples':sum(r['eligible'] for r in rows),'worst_eligible_curve_error':max(r['eligible_max_curve_error'] for r in rows),'stale_false_safe_worst_curve_error':max(r['stale_false_safe_max_curve_error'] for r in rows),'generic_contract_points':723600},'cases':rows,'hashes':{'source':sha256(A/'probe.cpp'),'recipe':sha256(A/'run.py'),'binary':sha256(P/'probe.dylib'),'shared_header':sha256(I/'dsp_lab/runtime_knee_interval.hpp'),'actual_input':sha256(Path('/private/tmp/fatstack-r2-085/automated-capture.npy')),'raw_records':sha256(P/'complete-records.npz'),'PLAN':sha256(A/'PLAN.json')},'conclusion':'Knee interval history matters under automation; first-knee eligibility can leave approximation domain. Conservative dynamic interval includes every observed high-rate argument. This is not an oversampling selector or cheap whole-wrapper path.','limits':['Isolated actual interpolation/curve test, not full SDK output/controller or state proof. Actual085 metadata captures both Fatness/Color/Gain automation but source input capture is native.','Interval uses actual current chunk interpolated extrema; computing eligibility itself has cost and no work-saving implementation or CPU timing is claimed.','Outward Float interval assumes IEEE round-nearest without fast-math/FTZ changes; no universal platform/libm proof. Taylor analytic real remainder on.25 is from013; Float curve allowance remains measured, not formal.','No independent quality-over1x/reference, hardware or listening acceptance. Product32-frame latency unchanged because no candidate integration.','Native generic contracts only; vendor/CMSIS accumulation not part of this isolated probe.'],'candidate_path':str(P/'probe.dylib')}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
