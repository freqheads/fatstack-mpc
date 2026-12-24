from pathlib import Path
import sys,json,subprocess,hashlib,shutil
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
P=Path(__file__).resolve().parent; ROOT=P.parents[3]; W=Path('/private/tmp/fatstack-r3-096')
rows=[];fail=[];cmds=[];hashes={};raw={};cache={}
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def metrics(a,b):
 d=a.astype(float)-b.astype(float);return dict(peak=float(abs(d).max()),rms=float(np.sqrt(np.mean(d*d))),unequal_words=int(np.count_nonzero(a.view('u4')!=b.view('u4'))))
plan={'rates':[44100,48000],'routes':['default','fixed','adaptive'],'candidates':['post-balanced','post-contiguous'],'ceilings':[1,2,4,8],'mix':[0,.5,1],'lifecycle':['startup','settled','suspend_resume','program_reset'],'block':128,'callback_partition':'all lifecycle controls split at rate//4 identically, including no-event; last callback partial','controls':[0,0,0],'amplitude':[.001,-.000413],'impulse_onset':'0 startup, rate//2 others','event_frame':'rate//4','program_reset':'factory program0 dispatch then restore neutral controls, selected ceiling, AG0 and requested Mix before next callback; SDK stateLoadPending causes actual reset','declared_delay_frames':32,'dry_gate':1e-7,'mix_algebra_gate':1e-6,'primary':'complete original stereo record; no fit/trim/gain/delay compensation','phase':'whole-record complex FFT ratios, no fitting; settled diagnostic separate from startup, wet relative own1x and dry relative analytical32 delay'}
write_json(P/'plan.json',plan)
for candidate in plan['candidates']:
 stage=Path('/private/tmp/fatstack-r3-'+candidate)
 for route in plan['routes']:
  lib=stage/(route+'.dylib');hashes[str(lib)]=sha256(lib)
  for rate in plan['rates']:
   for life in plan['lifecycle']:
    onset=0 if life=='startup' else rate//2;event={'suspend_resume':1,'program_reset':2}.get(life,0)
    x=np.zeros((rate+4096,2),dtype='f4');x[onset]=plan['amplitude'];ref=np.zeros_like(x);ref[onset+32]=x[onset]
    raw[f'input_{rate}_{life}']=x;raw[f'dryref32_{rate}_{life}']=ref
    base=None
    for mode,factor in enumerate(plan['ceilings']):
     outs=[];metadata=[]
     for mix in plan['mix']:
      cmd=[str(W/'probe'),str(lib),str(rate),'128',str(mode),str(mix),str(len(x)),str(event),str(rate//4)]
      cmds.append(cmd);z=subprocess.run(cmd,input=x.tobytes(),capture_output=True,check=True)
      y=np.frombuffer(z.stdout,dtype='f4').reshape(-1,2).copy();outs.append(y);metadata.append(json.loads(z.stderr))
      key=f'{candidate}_{route}_{rate}_{life}_{factor}_{mix}';raw[key]=y;cache[key]=y
     dry,half,wet=outs;H=np.fft.rfft(wet[:,0].astype(float));D=np.fft.rfft(dry[:,0].astype(float));R=np.fft.rfft(ref[:,0].astype(float))
     if base is None:base=H
     freq=np.fft.rfftfreq(len(x),1/rate);band=(freq>=40)&(freq<=min(20000,20000*rate/48000))&(abs(base)>1e-12)
     ratio=H[band]/base[band];dr=D[band]/R[band];wd=H[band]/np.where(abs(D[band])>1e-20,D[band],1e-20)
     row=dict(candidate=candidate,route=route,rate=rate,lifecycle=life,ceiling=factor,input_sha256=digest(x),analytical_delay_frames=32,reported=metadata,output_sha256=[digest(y)for y in outs],dry_vs_declared32=metrics(dry,ref),half_mix_vs_endpoint_average=metrics(half,((dry.astype(float)+wet.astype(float))*.5).astype('f4')),wet_peak_index=int(np.argmax(abs(wet[:,0]))),dry_peak_index=int(np.argmax(abs(dry[:,0]))),wet_relative_own1x_phase_deg_max=float(abs(np.angle(ratio,deg=True)).max()),wet_relative_own1x_db_min=float((20*np.log10(np.maximum(abs(ratio),1e-300))).min()),wet_relative_own1x_db_max=float((20*np.log10(np.maximum(abs(ratio),1e-300))).max()),dry_relative_delay32_phase_deg_max=float(abs(np.angle(dr,deg=True)).max()),wet_dry_phase_deg_max=float(abs(np.angle(wd,deg=True)).max()))
     rows.append(row)
     for field,gate in [('dry_vs_declared32',1e-7),('half_mix_vs_endpoint_average',1e-6)]:
      if row[field]['peak']>gate:fail.append(dict(case=len(rows)-1,gate=field,threshold=gate,**row[field]))
comparisons=[]
for candidate in plan['candidates']:
 for route in plan['routes']:
  for rate in plan['rates']:
   for factor in plan['ceilings']:
    for mix in plan['mix']:
     k=f'{candidate}_{route}_{rate}_';tail=f'_{factor}_{mix}'
     comparisons.append(dict(candidate=candidate,route=route,rate=rate,ceiling=factor,mix=mix,suspend_resume_vs_settled=metrics(cache[k+'suspend_resume'+tail],cache[k+'settled'+tail]),program_reset_vs_settled=metrics(cache[k+'program_reset'+tail],cache[k+'settled'+tail])))
with audio_workspace() as s:
 np.savez_compressed(s/'records.npz',**raw);shutil.copy2(s/'records.npz',W/'records.npz')
for f in [P/'run.py',P/'probe.cpp',P/'plan.json',W/'probe',W/'records.npz',ROOT/'experiments/adaptive-oversampling/host.cpp',Path(sys.modules['dsp_lab.provenance'].__file__),Path(sys.modules['dsp_lab.workspace'].__file__)]:hashes[str(f)]=sha256(f)
for candidate in plan['candidates']:
 stage=Path('/private/tmp/fatstack-r3-'+candidate)
 for tree in [stage/'src',stage/'dsp-lab/src/dsp_lab/include']:
  for f in tree.rglob('*'):
   if f.is_file():hashes[str(f)]=sha256(f)
write_json(P/'result.json',dict(worker_id='096',question='Reported and measured32-frame delay, phase, wetdry and reset on corrected post-gain candidates',kind='bounded_native_sdk_response_diagnostic',status='complete_with_retained_hypothesis_failures' if fail else 'complete',method=plan,commands=[json.load(open(P/'build-command.json')),*cmds],hashes=hashes,scalar_metrics=rows,lifecycle_comparisons=comparisons,full_failures=fail,conclusion='Read README; startup dry hypothesis failures retained separately from settled delay checks. Reported32 checked every callback. Phase is measured and no wet fidelity threshold is inferred.',limitations=['Neutral low-level impulse only; no hot nonlinear fidelity or adaptive transition certification.','Default/fixed/adaptive binary labels are routes; low-level input does not prove actual internal factor exercised.','Suspend/resume is deliberately preserved-state in source, not full reset; program-reset path exercises actual SDK stateLoadPending reset.','Only128-frame callbacks. Known44.1k partition/startup failures remain.','Wet impulse peaks are descriptive, never latency proof. Whole-record startup FFT includes autonomous output.','No CPU/device/listening or production edits.'],artifacts=dict(runnable=str(P/'run.py'),raw=str(W/'records.npz'),plan=str(P/'plan.json'))))
print(json.dumps(dict(rows=len(rows),failures=len(fail),settled_dry_max=max(r['dry_vs_declared32']['peak']for r in rows if r['lifecycle']=='settled'),mix_max=max(r['half_mix_vs_endpoint_average']['peak']for r in rows))))
