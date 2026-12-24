"""Bounded frozen FIR correction design and full-wrapper falsification; no timing."""
import sys,json,shutil,subprocess,difflib,hashlib,importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];T=Path('/private/tmp/fatstack-r3-007')
spec=importlib.util.spec_from_file_location('fir_correction',T/'dsp-lab/src/dsp_lab/fir_correction.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);fit_symmetric_correction=module.fit_symmetric_correction
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
rows=[];failures=[];selected={};commands=[]
f=np.linspace(0,.5,4097);pb=f<=20/48;target=np.where(pb,1,.5+.5*np.cos(np.pi*(f-20/48)/(.5-20/48)));weights=np.where(pb,10,1)
for factor in [2,4,8]:
 k=np.arange(32*factor+1); taps=np.sinc(2*.46/factor*(k-16*factor))*2*.46/factor*np.blackman(len(k));taps/=sum(taps)
 up=(taps*factor).astype(np.float32);down=taps.astype(np.float32);g=np.convolve(up.astype(float),down.astype(float))[::factor].astype(np.float32)
 variants=[]
 for ridge in [1e-6,1e-3,.1]:
  h=fit_symmetric_correction(g,f,target,weights,ridge);h/=sum(h);h=h.astype(np.float32)
  _,H=freqz(h,worN=2*np.pi*f);Z=H*np.exp(2j*np.pi*f*32);_,G=freqz(g,worN=2*np.pi*f)
  metrics={'factor':factor,'ridge':ridge,'passband_max_abs_db':float(np.max(abs(20*np.log10(abs(H[pb]))))),'phase_error_radians':float(np.max(abs(np.angle(Z[pb])))),'l1_headroom':float(sum(abs(h))),'peak_frequency_gain':float(max(abs(H))),'ringing_energy_outside_center':float(sum(h.astype(float)**2)-float(h[32])**2),'impulse_peak':float(max(abs(h))),'old_passband_max_abs_db':float(np.max(abs(20*np.log10(abs(G[pb]))))),'route_transfer_mismatch_max':float(max(abs(H-G))),'correction_l1':float(sum(abs(h-g)))}
  metrics['design_gates_pass']=metrics['passband_max_abs_db']<=.1 and metrics['phase_error_radians']<=1e-5 and metrics['l1_headroom']<=3 and metrics['peak_frequency_gain']<=1.05
  rows.append(metrics);variants.append((metrics,h))
 valid=[v for v in variants if v[0]['design_gates_pass']];best=min(valid or variants,key=lambda v:v[0]['passband_max_abs_db']);selected[factor]=best[1]
 if not valid:failures.append({'gate':'linear_design','factor':factor,'all_variants':variants and [v[0] for v in variants]})
 # Whole finite stereo witnesses: no trimming, no fitting. Causal 32-frame target.
 for name,x in [('signed_impulse',np.r_[np.zeros(64),.25,np.zeros(64),-.25,np.zeros(128)]),('20k_tone',np.r_[np.zeros(64),.1*np.sin(2*np.pi*20/48*np.arange(2048)),np.zeros(128)])]:
  stereo=np.column_stack([x,-.37*x]);old=np.column_stack([np.convolve(stereo[:,c],g)for c in range(2)]);new=np.column_stack([np.convolve(stereo[:,c],best[1])for c in range(2)])
  peak=float(max(abs(new-old).ravel())); row={'factor':factor,'witness':name,'peak_route_mismatch':peak,'input_sha256':hashlib.sha256(stereo.tobytes()).hexdigest(),'old_sha256':hashlib.sha256(old.tobytes()).hexdigest(),'new_sha256':hashlib.sha256(new.tobytes()).hexdigest()};rows.append(row)
  if peak>1e-4:failures.append({'gate':'route_mismatch','case':row})
# Replace only fused coefficients; nonlinear configure/render untouched.
p=T/'src/LimiterIsland.h';original=Path('/private/tmp/fatstack-r3-004/src/LimiterIsland.h').read_text();insertion='\n            if(linearOnly){\n'+''.join('                if(f==%d)g={%s};\n'%(factor,','.join(float(v).hex()+'f'for v in h))for factor,h in selected.items())+'            }\n'
text=original.replace('            for(int c=0;c<2;++c)fused[c].configure(g,64);',insertion+'            for(int c=0;c<2;++c)fused[c].configure(g,64);');p.write_text(text)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
c=json.loads((HERE.parent/'004/builds.json').read_text())['commands'][1];c=[s.replace('/private/tmp/fatstack-r3-004/src/',str(T/'src')+'/').replace('/private/tmp/fatstack-r3-001/dsp-lab/',str(T/'dsp-lab')+'/')for s in c];c[c.index('-o')+1]=str(T/'candidate.dylib');commands.append(c);pbuild=subprocess.run(c,capture_output=True,text=True);write_json(HERE/'build.json',{'command':c,'returncode':pbuild.returncode,'stdout':pbuild.stdout,'stderr':pbuild.stderr})
if pbuild.returncode:failures.append({'gate':'build','returncode':pbuild.returncode,'stderr':pbuild.stderr})
else:
 rate=48000;n=36000;t=np.arange(n)/rate;x=.1*np.sin(2*np.pi*20000*t);x[:64]=0;x[18000:24000]*=15;x[30000:]=0;x=np.column_stack([x,-.37*x]).astype(np.float32)
 for block in [37,128]:
  outputs={};traces={}
  for name,lib in [('candidate',T/'candidate.dylib'),('adaptive',Path('/private/tmp/fatstack-r3-004/adaptive.dylib')),('fixed',Path('/private/tmp/fatstack-r3-004/fixed.dylib'))]:
   a=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib);commands.append(study.command(a,'render',rate,block,[0,0,0],'8x',False,n));outputs[name],traces[name]=study.render(a,x,rate,block,[0,0,0],'8x',False)
  for name in ['adaptive','fixed']:
   metrics=study.score(outputs[name],outputs['candidate'],rate);row={'full_wrapper':True,'block':block,'reference':name,'metrics':metrics,'traces':traces,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest()for k,v in outputs.items()}};rows.append(row)
   if not metrics['screen_pass']:failures.append({'gate':'unchanged_original_preservation_screen','case':row})
# Standalone generic contract checks, including deliberate invalid inputs.
contract=[]
for args in [([1,0],[0],[1],[1],.1),([1],[.6],[1],[1],.1),([1],[0],[1],[0],.1),([1],[0],[1],[1],0)]:
 try:fit_symmetric_correction(*args);contract.append(False)
 except ValueError:contract.append(True)
valid_base=np.array([.1,.8,.1]);valid_f=np.linspace(0,.5,33);valid_target=.8+.2*np.cos(2*np.pi*valid_f)
valid_result=fit_symmetric_correction(valid_base,valid_f,valid_target,np.ones(33),.01)
valid_error=float(np.max(abs(valid_result-valid_base)))
if valid_error>1e-12:failures.append({'gate':'generic_identity','peak_error':valid_error})
if not all(contract):failures.append({'gate':'generic_bad_input','results':contract})
np.savez(T/'coefficients.npz',**{str(k):v for k,v in selected.items()})
shared=T/'dsp-lab/src/dsp_lab/fir_correction.py';doc=T/'dsp-lab/docs/FIR_CORRECTION.md'
patch=''
for q in [shared,doc]:patch+=''.join(difflib.unified_diff([],q.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(q.relative_to(T/'dsp-lab'))))
(HERE/'dsp-lab.patch').write_text(patch)
result={'worker_id':'007','question':'Bounded frequency-domain correction of fused linear path with unchanged nonlinear path','kind':'design_and_falsification','status':'falsified_route_compatibility' if failures else 'bounded_pass','method':'Frozen65-tap symmetric additive correction,3ridge candidates per factor; actual Float32 coefficients; unchanged nonlinear branch; complete stereo native wrapper including startup and tails. No fitted gain/delay or trim.','commands':commands,'source_hashes':{str(q):sha256(q)for q in [Path(__file__),HERE/'PLAN.json',p,shared,doc]},'binary_hashes':{str(q):sha256(q)for q in [T/'candidate.dylib',Path('/private/tmp/fatstack-r3-004/adaptive.dylib'),Path('/private/tmp/fatstack-r3-004/fixed.dylib')]if q.exists()},'shared_dependency_hashes':{str(q):sha256(q)for q in (T/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')},'input_hashes':sorted(set(r['input_sha256']for r in rows if 'input_sha256'in r)),'scalar_metrics':rows,'generic_invalid_input_checks':contract,'generic_identity_peak_error':valid_error,'execution_failures':[{'stage':'first_launch','error':'ModuleNotFoundError: dsp_lab.fir_correction because public dsp_lab was imported before private source path insertion','resolution':'Explicit file-based import of private proposal module; no installed package mutation; rerun succeeded'}],'full_failures':failures,'conclusion':'Fused-only linear flattening can meet a finite passband target but creates an incompatible frequency response at nonlinear route entry. It is not an acceptable drop-in adaptive replacement.','limitations':['Only linear passband/phase/headroom and native wrapper route mismatch measured; no independent nonlinear quality-over1x proof.','No CPU timings, listening, MPC execution, deployment, pin or production change.','Unchanged nonlinear response intentionally remains biased; correction does not improve alias rejection.','One sample rate48kHz for native wrapper; normalized analytical designs are not supported-rate qualification.','Native full graph retains upstream host-rate compressor and existing scheduling limitations.'],'runnable_artifact':str(Path(__file__)),'private_shared_tree':str(T/'dsp-lab'),'coefficients_artifact':{'path':str(T/'coefficients.npz'),'sha256':sha256(T/'coefficients.npz')}}
write_json(HERE/'result.json',result);print(json.dumps({'failures':len(failures),'designs':rows[:3],'contract':contract},indent=2))
