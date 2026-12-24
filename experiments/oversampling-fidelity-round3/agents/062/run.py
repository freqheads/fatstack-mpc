from pathlib import Path
import sys,json,subprocess,hashlib,shutil
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
P=Path(__file__).resolve().parent;ROOT=P.parents[3];W=Path('/private/tmp/fatstack-r3-062');res=json.load(open(ROOT/'experiments/oversampling-fidelity-round3/resources.json'));rows=[];fail=[];cmds=[];hashes={};raw={}
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def metrics(a,b):
 d=a.astype(float)-b.astype(float);return {'peak':float(abs(d).max()),'rms':float(np.sqrt(np.mean(d*d))),'unequal_words':int(np.count_nonzero(a.astype('f4').view('u4')!=b.astype('f4').view('u4')))}
def render(lib,x,rate,c,f,mix):
 cmd=[str(W/'probe'),str(lib),str(rate),'128',*[str(v)for v in c],str(f),str(mix),str(len(x))];cmds.append(cmd)
 z=subprocess.run(cmd,input=x.tobytes(),capture_output=True,check=True);return np.frombuffer(z.stdout,dtype='f4').reshape(-1,2).copy()
# Freeze objective before renders; thresholds do not imply audibility or wet flatness.
plan={'rates':[44100,48000,96000],'contexts':{'neutral':[0,0,0],'controlled':[40,25,-3]},'factors':[1,2,4,8],'mix':[0,.5,1],'impulse':{'amplitude':.001,'right':-.413,'startup':0,'settled_secondary':'rate//2 samples of preceding silence; no warmup deletion in primary metrics'},'latency':32,'passband_hz':'40 .. min(20000,20000*rate/48000); root guardband rate scaling retained','phase':'complex ratio against same-path measured fixed1x, no gain/phase fit; phase wrapped to [-180,180]','algebra_gate_peak':1e-6,'scope':'finite corpus diagnostic; no universal/fidelity/subjective threshold'}
write_json(P/'plan.json',plan)
for variant in ['balanced','sparse050']:
 for kind in ['fixed','adaptive']:
  lib=Path(res['round3_candidates'][variant][kind]);hashes[str(lib)]=sha256(lib)
  for rate in plan['rates']:
   for context,c in plan['contexts'].items():
    for life,onset in [('startup',0),('settled_secondary',rate//2)]:
     x=np.zeros((rate+4096,2),dtype='f4');x[onset]=[.001,-.000413];raw[f'x_{rate}_{life}']=x
     dryref=np.pad(x,((32,0),(0,0)))[:len(x)]
     base=None
     for f,factor in enumerate(plan['factors']):
      outs=[render(lib,x,rate,c,f,m) for m in plan['mix']]
      for m,y in zip(plan['mix'],outs):raw[f'{variant}_{kind}_{rate}_{context}_{life}_{factor}_{m}']=y
      dry,half,wet=outs
      null=metrics(half,(dry.astype(float)*.5+wet.astype(float)*.5).astype('f4'))
      # Declared impulse origin/32-frame delay only; no fitted phase or gain.
      H=np.fft.rfft(wet[:,0].astype(float));D=np.fft.rfft(dry[:,0].astype(float));freq=np.fft.rfftfreq(len(wet),1/rate)
      if base is None:base=H
      band=(freq>=40)&(freq<=min(20000,20000*rate/48000))&(abs(base)>1e-12)
      ratio=H[band]/base[band];mag=20*np.log10(np.maximum(abs(ratio),1e-300));phase=np.angle(ratio,deg=True)
      ratio_wd=H[band]/np.where(abs(D[band])>1e-20,D[band],1e-20)
      points=[]
      for hz in [40,100,1000,10000,min(20000,20000*rate/48000)]:
       k=int(np.argmin(abs(freq-hz)));r=H[k]/base[k] if abs(base[k])>1e-20 else complex(float('nan'))
       points.append({'hz':float(freq[k]),'relative_1x_db':float(20*np.log10(max(abs(r),1e-300))),'relative_1x_phase_deg':float(np.angle(r,deg=True))})
      row={'variant':variant,'kind':kind,'rate':rate,'context':context,'lifecycle':life,'factor':factor,'input_sha256':digest(x),'output_sha256':[digest(z)for z in outs],'dry_vs_declared32':metrics(dry,dryref),'half_mix_vs_endpoint_average':null,'wet_vs_same_path_fixed1x':None,'wet_peak_index':int(np.argmax(abs(wet[:,0]))),'dry_peak_index':int(np.argmax(abs(dry[:,0]))),'relative_measured_1x_magnitude_db_min':float(mag.min()),'relative_measured_1x_magnitude_db_max':float(mag.max()),'relative_measured_1x_wrapped_phase_deg_max_abs':float(abs(phase).max()),'wet_dry_magnitude_db_min':float(20*np.log10(np.maximum(abs(ratio_wd),1e-300)).min()),'wet_dry_magnitude_db_max':float(20*np.log10(np.maximum(abs(ratio_wd),1e-300)).max()),'points':points}
      if f==0:one=wet
      row['wet_vs_same_path_1x_whole_record']=metrics(wet,one)
      rows.append(row)
      if null['peak']>1e-6:fail.append({'gate':'half_mix_endpoint_algebra_peak_1e-6','case':len(rows)-1,'peak':null['peak']})
      if row['dry_vs_declared32']['peak']>1e-7:fail.append({'gate':'dry_delay_peak_1e-7','case':len(rows)-1,'peak':row['dry_vs_declared32']['peak']})
with audio_workspace() as s:
 np.savez_compressed(s/'records.npz',**raw);shutil.copy2(s/'records.npz',W/'records.npz')
for p in [P/'run.py',P/'probe.cpp',P/'plan.json',ROOT/'experiments/adaptive-oversampling/host.cpp',W/'probe',W/'records.npz',Path(sys.modules['dsp_lab.provenance'].__file__),Path(sys.modules['dsp_lab.workspace'].__file__)]:hashes[str(p)]=sha256(p)
for variant in ['balanced','050']:
 stage=Path('/private/tmp/fatstack-r3-'+variant)
 for p in (stage/'src').rglob('*'):
  if p.is_file():hashes[str(p)]=sha256(p)
 for p in (stage/'dsp-lab/src/dsp_lab/include').rglob('*.hpp'):hashes[str(p)]=sha256(p)
write_json(P/'result.json',{'worker_id':'062','question':'Actual SDK wet/dry full response/transient/phase at declared32 delay for balanced and sparse050 current matched paths','kind':'native_sdk_response_diagnostic','status':'complete_with_retained_failures' if fail else 'complete_measurement_no_algebra_failure','method':plan,'commands':[json.load(open(P/'build-command.json')),*cmds],'hashes':hashes,'scalar_metrics':rows,'full_failures':fail,'conclusion':'See response ranges and retained startup/secondary diagnostics. Endpoint algebra and dry delay tests are functional checks; no wet-flatness, fidelity or phase acceptance inferred.','limitations':['Known 44.1k startup HP gate056 unchanged. No silent sample-rate lifecycle fix.','Silence-delayed impulse is a secondary diagnostic, not a replacement for raw startup.','Low-level impulse measures this finite operating point; nonlinear hot transients, automation, multitone intermodulation and long-memory dynamics remain outside this bounded task.','Only128-frame callback; previous partition failures remain.','FFT impulse ratios include complete recorded startup/tail, no fitted compensation; impulse peak alone cannot certify phase or lookahead.','Measured1x baseline is each binary/kind own1x, not an assumption of EQ/color flatness.','No CPU, listening, MPC execution, hardware, production changes or fidelity-over1x claim.'],'artifacts':{'runnable':str(P/'run.py'),'full_records':str(W/'records.npz'),'plan':str(P/'plan.json')}})
print('rows',len(rows),'functional failures',len(fail),'max phase',max(r['relative_measured_1x_wrapped_phase_deg_max_abs']for r in rows),'max dry err',max(r['dry_vs_declared32']['peak']for r in rows),'max mix err',max(r['half_mix_vs_endpoint_average']['peak']for r in rows))
subprocess.run([sys.executable,str(P/'analyze.py')],check=True)
