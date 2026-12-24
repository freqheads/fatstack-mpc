"""Frozen FATSTACK-specific desired component retention experiment (no timing)."""
from pathlib import Path
import sys,json,ctypes,subprocess,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
from dsp_lab.cpp import get_include
from dsp_lab import signals
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-067');plan=json.loads((A/'plan.json').read_text())
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
source=R/'experiments/oversampling-near1x-round2/agents/085/capture.cpp'
s=source.read_text().replace('int automate){','int automate,int rate){').replace('core.prepare(48000,128)','core.prepare(rate,128)');(O/'capture.cpp').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r2-001/src','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-shared','-dynamiclib',str(O/'capture.cpp'),'-o',str(O/'capture.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
cap=ctypes.CDLL(str(O/'capture.dylib'));cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int,ctypes.c_int];cap.postgain.restype=ctypes.c_float
refpath=Path('/private/tmp/fatstack-r2-003/reference.dylib');ref=ctypes.CDLL(str(refpath));ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
libs={c:{m:Path('/private/tmp/fatstack-r3-'+('balanced'if c=='balanced'else'050'))/(m+'.dylib')for m in ['fixed','adaptive']}for c in plan['candidates']}
hashes={str(p):sha256(p)for p in [A/'plan.json',Path(__file__),source,O/'capture.cpp',O/'capture.dylib',refpath,R/'experiments/oversampling-near1x-round2/agents/003/reference.cpp',Path('/private/tmp/fatstack-stable-island-final/host'),*[v for d in libs.values()for v in d.values()]]}
hashes['sources']={str(p):sha256(p)for root in [Path('/private/tmp/fatstack-r2-001/src'),Path('/private/tmp/fatstack-r3-balanced/src'),Path('/private/tmp/fatstack-r3-050/src')]for p in root.rglob('*')if p.is_file()}
hashes['shared']={str(p):sha256(p)for root in [Path(get_include()),Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include'),Path('/private/tmp/fatstack-r3-050/dsp-lab/src/dsp_lab/include')]for p in root.rglob('*.hpp')}
inputs={}
for c in plan['cases']:
 t=signals.time_axis(c['rate'],plan['frames']);vs=[]
 for ch in range(2):
  v=(-1 if ch else 1)*c['bias']+sum(signals.tone(t+(c['phase']+ch*.43)/(2*np.pi*f),f,a)for f,a in zip(c['frequencies'],c['amplitudes']))
  if ch:v*=.81
  v[:c['onset']]=0
  if 'cold_hot'in c['name']:
   pilot=(-1 if ch else 1)*c['bias']+sum(signals.tone(t+(c['phase']+ch*.43)/(2*np.pi*f),f,a)for f,a in zip(c['frequencies'],c['amplitudes']))
   v[768:c['onset']]=pilot[768:c['onset']]*(.008*(.81 if ch else 1))
  v[plan['active_end']:]=0;vs.append(v)
 inputs[c['name']]=np.column_stack(vs).astype('f4')
np.savez(O/'inputs.npz',**inputs);hashes['inputs']=sha256(O/'inputs.npz');write_json(A/'pre-output-hashes.json',hashes)
def render(path,x,rate,factor):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=path),x,rate,128,plan['controls'],factor)
def project(y,rate,f,delay):
 ix=np.arange(*plan['projection']['region']);return np.mean(y[ix,:]*np.exp(-2j*np.pi*f*(ix[:,None]-delay)/rate),axis=0)*(1 if f==0 else 2)
def components(c):
 f1,f2=c['frequencies'];r=c['rate'];out=[('desired_dc',0),('desired_f1',f1),('desired_f2',f2),('desired_difference',f2-f1),('desired_imd3_lower',abs(2*f1-f2)),('desired_imd3_upper',2*f2-f1),('desired_h2_f1',2*f1),('desired_h2_f2',2*f2)]
 out=[(k,f)for k,f in out if 0<=f<r/2]
 for label,f in [('folded_3f1',3*f1),('folded_3f2',3*f2),('folded_sum3',2*f2+f1)]:
  if f>r/2:
   ff=abs((f+r/2)%r-r/2);out.append((label,ff))
 return out
raw={};rows=[];failures=[]
for c in plan['cases']:
 name=c['name'];rate=c['rate'];x=inputs[name];n=len(x);capt=np.empty((n,8),'f8');cap.capture(x,n,*plan['controls'],capt,0,rate);raw[name+'_capture']=capt
 refs={}
 for factor in [64,128]:
  yy=[]
  for ch in range(2):
   src=np.ascontiguousarray(capt[:,ch]);k=np.ascontiguousarray(capt[:,2],dtype='f4');y=np.empty(n,'f8');ref.reference(src,k,y,n,factor,128,.49);yy.append(y)
  refs[factor]=(np.column_stack(yy).astype('f4')*np.float32(cap.postgain())).astype('f4');raw[name+'_reference'+str(factor)]=refs[factor]
 rr=refs[128];rrp=np.pad(rr,((0,96),(0,0)));observed=np.pad(capt[:,4:6].astype('f4'),((32,0),(0,0)))[:n]
 row={'case':name,'rate':rate,'diagnostic_only':c['diagnostic_only'],'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'premises':{'unity_outputgain':bool(np.all(capt[:,3]==1)),'finite_capture':bool(np.isfinite(capt).all()),'captured_peak':float(abs(capt[:,:2]).max()),'knee_min':float(capt[:,2].min()),'knee_max':float(capt[:,2].max()),'crossing_samples':int(np.count_nonzero(abs(capt[:,:2])>capt[:,2:3]))},'reference_convergence':study.score(rr,refs[64],rate),'candidate_1x_identity':{},'tests':[]}
 if not row['reference_convergence']['screen_pass']:failures.append({'case':name,'gate':'reference_convergence','metrics':row['reference_convergence']})
 for candidate,paths in libs.items():
  one,_=render(paths['fixed'],x,rate,'1x');raw[name+'_'+candidate+'_one']=one;ident=study.score(observed,one,rate);row['candidate_1x_identity'][candidate]=ident
  if ident['unequal_float_words']:failures.append({'case':name,'candidate':candidate,'gate':'actual1x_premise','metrics':ident})
  one_metric=study.score(rrp,np.pad(one,((96,0),(0,0))),rate)
  for factor in plan['ceilings']:
   ys={}
   for mode,path in paths.items():
    y,trace=render(path,x,rate,factor);ys[mode]=y;raw[name+'_'+candidate+'_'+mode+factor]=y
    aligned=study.score(rrp,np.pad(y,((96,0),(0,0))),rate);tests=[]
    for label,hz in components(c):
     aa=project(rr,rate,hz,128);bb=project(y,rate,hz,32);cc=project(refs[64],rate,hz,128)
     for ch in range(2):
      a=aa[ch];b=bb[ch];conv=cc[ch];gain=float(20*np.log10(max(abs(b),1e-30)/max(abs(a),1e-30)));phase=float(np.angle(b/a))if abs(a)>1e-20 else None
      conv_gain=float(20*np.log10(max(abs(conv),1e-30)/max(abs(a),1e-30)));conv_phase=float(np.angle(conv/a))if abs(a)>1e-20 else None
      applicable=label.startswith('desired')and abs(a)>1e-5
      passed=bool(abs(gain)<=.1 and phase is not None and abs(phase)<=.01)
      item={'component':label,'hz':hz,'channel':ch,'reference_complex':[float(a.real),float(a.imag)],'candidate_complex':[float(b.real),float(b.imag)],'reference_magnitude':float(abs(a)),'candidate_magnitude':float(abs(b)),'complex_error':float(abs(b-a)),'gain_error_db':gain,'phase_error_rad':phase,'reference64_gain_error_db':conv_gain,'reference64_phase_error_rad':conv_phase,'gate_applicable':bool(applicable),'pass':passed,'diagnostic_only':c['diagnostic_only'],'alias_exclusive':False}
      tests.append(item)
      if applicable and not passed:failures.append({'case':name,'candidate':candidate,'mode':mode,'factor':factor,'gate':'desired_component','metrics':item})
    item={'candidate':candidate,'mode':mode,'factor':factor,'raw':study.score(rr,y,rate),'analytical96':aligned,'rms_improvement_over1x_db':one_metric['residual_rms_dbfs']-aligned['residual_rms_dbfs'],'components':tests,'selection':trace};row['tests'].append(item)
    if not aligned['screen_pass']:failures.append({'case':name,'candidate':candidate,'mode':mode,'factor':factor,'gate':'primary_complete_analytical96','metrics':aligned})
   m=study.score(ys['fixed'],ys['adaptive'],rate);row.setdefault('adaptive_vs_fixed',[]).append({'candidate':candidate,'factor':factor,'metrics':m})
   if not m['screen_pass']:failures.append({'case':name,'candidate':candidate,'factor':factor,'gate':'adaptive_vs_fixed','metrics':m})
 rows.append(row);write_json(O/'progress.json',{'completed':[v['case']for v in rows]});print(name,'cross',row['premises']['crossing_samples'],'reference',row['reference_convergence']['screen_pass'],flush=True)
with audio_workspace()as tmp:
 p=tmp/'records.npz';np.savez(p,**raw);(O/'records.npz').write_bytes(p.read_bytes())
hashes['records']=sha256(O/'records.npz')
qualified=[r for r in rows if not r['diagnostic_only']];tests=[t for r in qualified for t in r['tests']];desired=[d for t in tests for d in t['components']if d['gate_applicable']]
summary={'fresh_cases':len(rows),'qualified_domain_cases':len(qualified),'diagnostic44100_cases':len(rows)-len(qualified),'observer_exact_tests':sum(v['unequal_float_words']==0 for r in rows for v in r['candidate_1x_identity'].values()),'observer_tests':sum(len(r['candidate_1x_identity'])for r in rows),'reference_convergence_passes':sum(r['reference_convergence']['screen_pass']for r in rows),'primary_domain_passes':sum(t['analytical96']['screen_pass']for t in tests),'primary_domain_tests':len(tests),'desired_domain_passes':sum(d['pass']for d in desired),'desired_domain_tests':len(desired),'worst_desired_gain_abs_db':max(abs(d['gain_error_db'])for d in desired),'worst_desired_phase_abs_rad':max(abs(d['phase_error_rad'])for d in desired),'full_failure_count':len(failures)}
write_json(A/'result.json',{'worker_id':'067','question':'Desired harmonic/IMD retention of actual BALANCED and050 changed filters vs independent longer clipper reference','kind':'fresh_retention_falsification','status':'complete','method':plan,'commands':[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(Path(__file__))]],'hashes':hashes,'dsp_lab':toolchain(),'summary':summary,'scalar_metrics':rows,'full_failures':failures,'conclusion':'See summary and all retained failures. These are fresh desired-complex-component and complete-record tests; no universal fidelity or promotion claim.44.1k remains diagnostic only.','limitations':plan['limits']+['Prior001 observer source is used and actual current fixed1x outputs are checked bitwise per candidate/case. This does not independently prove every upstream state in every adaptive route.','Secondary projections are coherent for input tones, but generated upstream transients and nonlinear products can remain; folded bins contain desired/upstream leakage too.','Complete-record primary measurements include zero startup, quiet pilot, abrupt onset, silence and tails; secondary window is explicitly separate.','Reference converges64/128 only for frozen finite cases; no wholechain absolute alias oracle.'],'runnable_artifact':str(Path(__file__)),'raw_records':str(O/'records.npz')});print(json.dumps(summary,indent=2))
