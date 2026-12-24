from pathlib import Path
import sys,json,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-079')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
plan={'rates':[44100,48000],'frames':16384,'event_frame':512,'burst_frames':127,'tail_start':1024,'controls':[0,0,-6],'factors':['1x','2x','4x','8x'],'blocks':[37,128],'fixtures':['positive_small','negative_small','positive_hot','negative_hot','near_nyquist_hot'],'criteria':'Finite whole stereo output; final4096 samples peak <=1e-7; low-level signed impulse peak delay32 frames; block partition original study screen; adaptive versus fixed original screen retained as diagnostic, not universal equality requirement. Hot impulse/burst differences are expected nonlinear behavior, never corrected.','scope':'Actual complete wrappers plus analytical interpolation headroom from actual quantized taps; no new oracle or timing.'}
write_json(A/'plan.json',plan)
libs={(c,m):Path('/private/tmp/fatstack-r3-'+c)/(m+'.dylib')for c in ['balanced','050']for m in ['default','fixed','adaptive']}
files=[Path(__file__),A/'plan.json',R/'experiments/adaptive-oversampling/run_study.py',R/'experiments/adaptive-oversampling/host.cpp',Path('/private/tmp/fatstack-stable-island-final/host'),*libs.values()]
for c in ['balanced','050']:
 files+=list(Path('/private/tmp/fatstack-r3-'+c+'/src').glob('*.h'))
 files+=list(Path('/private/tmp/fatstack-r3-'+c+'/dsp-lab').rglob('*.hpp'))
hashes={str(p):sha256(p)for p in files};inputs={}
for name in plan['fixtures']:
 x=np.zeros((plan['frames'],2),dtype='f4');amp=.001 if 'small'in name else 3.;sgn=-1 if name.startswith('negative')else 1
 if name=='near_nyquist_hot':
  t=np.arange(plan['burst_frames']);x[512:639,0]=amp*np.cos(2*np.pi*.49*t);x[512:639,1]=-amp*.71*np.cos(2*np.pi*.487*t+.31)
 else:x[512]=[sgn*amp,-sgn*amp*.71]
 inputs[name]=x
np.savez(O/'inputs.npz',**inputs);hashes['inputs']=sha256(O/'inputs.npz');write_json(A/'pre-output-hashes.json',hashes)
raw=dict(inputs);rows=[];failures=[];filter_rows=[]
for candidate in ['balanced','050']:
 text=Path('/private/tmp/fatstack-r3-'+candidate+'/src/GuardbandCoefficients.h').read_text();body=text.split('prototype={')[1].split('};')[0];h=np.array([float.fromhex(s.strip().rstrip('f'))for s in body.split(',')if s.strip()],dtype='f4')
 for factor in [2,4,8]:
  taps=h[::8//factor].astype(float)*(8//factor);up=(taps*factor).astype('f4').astype(float);phases=[up[p::factor]for p in range(factor)]
  filter_rows.append({'candidate':candidate,'factor':factor,'tap_count':len(taps),'interpolation_delay_base_frames':(len(taps)-1)/2/factor,'paired_filter_delay_frames':(len(taps)-1)/factor,'signed_impulse_interpolated_peak':float(abs(up).max()),'bounded_input_interpolator_l1_peak_bound':float(max(abs(v).sum()for v in phases)),'constant_phase_gain_min':float(min(v.sum()for v in phases)),'constant_phase_gain_max':float(max(v.sum()for v in phases))})
for rate in plan['rates']:
 for name,x in inputs.items():
  for candidate in ['balanced','050']:
   outputs={}
   for mode in ['default','fixed','adaptive']:
    for factor in plan['factors']:
     blocks=[128] if mode=='default'else plan['blocks']
     for block in blocks:
      y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=libs[candidate,mode]),x,rate,block,plan['controls'],factor)
      key=f'{rate}_{name}_{candidate}_{mode}_{factor}_{block}';raw[key]=y;outputs[mode,factor,block]=y
      row={'key':key,'rate':rate,'fixture':name,'candidate':candidate,'mode':mode,'factor':factor,'block':block,'finite':bool(np.isfinite(y).all()),'output_peak':float(abs(y).max()),'peak_frame_each_channel':[int(np.argmax(abs(y[:,ch])))for ch in range(2)],'final4096_peak':float(abs(y[-4096:]).max()),'last_frame_above_1e_7':int(np.flatnonzero(np.max(abs(y),axis=1)>1e-7)[-1])if np.any(abs(y)>1e-7)else None,'trace':trace}
      row['peak_delay_each_channel']=[v-512 for v in row['peak_frame_each_channel']]
      if not row['finite']or row['final4096_peak']>1e-7:failures.append({'gate':'finite_tail','record':key,'peak':row['final4096_peak']})
      if 'small'in name and row['peak_delay_each_channel']!=[32,32]:failures.append({'gate':'small_impulse_peak_delay32','record':key,'observed':row['peak_delay_each_channel']})
      if block==128 and mode!='default':
       row['partition37_vs128']=study.score(outputs[mode,factor,37],y,rate)
       if not row['partition37_vs128']['screen_pass']:failures.append({'gate':'partition','record':key,'metrics':row['partition37_vs128']})
      if mode=='adaptive':
       row['adaptive_vs_fixed']=study.score(outputs['fixed',factor,block],y,rate)
       if not row['adaptive_vs_fixed']['screen_pass']:failures.append({'gate':'adaptive_vs_fixed_diagnostic','record':key,'metrics':row['adaptive_vs_fixed']})
      rows.append(row)
   print(rate,name,candidate,flush=True)
with audio_workspace()as tmp:
 p=tmp/'records.npz';np.savez(p,**raw);(O/'records.npz').write_bytes(p.read_bytes())
hashes['raw_records']=sha256(O/'records.npz')
result={'worker_id':'079','question':'Signed and near-Nyquist impulses for filter headroom/nonlinear settling with full finite stereo tails and32-frame budget','kind':'bounded_numeric_probe','status':'complete','method':plan,'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],'hashes':hashes,'scalar_metrics':rows,'filter_headroom':filter_rows,'full_failures':failures,'conclusion':'See retained finite-tail, low-level impulse delay and block screens. High-level oversampled-versus-base differences are nonlinear responses, not corrected errors. Analytical per-phase L1 bounds quantify potential interpolator headroom beyond isolated impulses.','limitations':['Two native sample rates and fixed controls only; no internal nonlinear checkpoint instrumentation or subjective quality claim.','A finite silent output tail does not establish all internal state is zero.','Peak location checks are narrower than full phase/group-delay qualification;32-frame host ABI assertion also executes on every render.','Default uses released full-core oversampling; fixed/adaptive use limiter island, so their differences are expected topology changes.','No oracle convergence, CPU timing, MPC execution, listening, deployment or production-readiness claim.'],'artifacts':{'runnable':str(Path(__file__)),'raw_records':str(O/'records.npz'),'inputs':str(O/'inputs.npz')}}
write_json(A/'result.json',result);print(json.dumps({'records':len(rows),'failures':len(failures),'headroom':filter_rows},indent=2))
