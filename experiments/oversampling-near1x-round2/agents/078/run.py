from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib,datetime
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; ROOT=A.parents[3]; P=Path('/private/tmp/fatstack-r2-078')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as s
LIBS={k:Path(v) for k,v in {'043':'/private/tmp/fatstack-r2-043/auto.dylib','041':'/private/tmp/fatstack-r2-041/auto.dylib','059':'/private/tmp/fatstack-r2-059/auto.dylib','bounded':'/private/tmp/fatstack-r2-bounded-proxy/auto.dylib','fixed':'/private/tmp/fatstack-stable-island-final/island.dylib','64':'/private/tmp/fatstack-swarm-005/64.dylib','128':'/private/tmp/fatstack-swarm-005/128.dylib'}.items()}
if '--freeze' in sys.argv:
 n=52789;rate=48000;t=signals.time_axis(rate,n);g=((t>.01937)&(t<.98291)).astype(float)
 # Sideband clusters of frequency-modulated carriers differ from previous independent tones/sweeps.
 l=.57*np.sin(2*np.pi*7013.17*t+2.43*np.sin(2*np.pi*523.71*t));r=.51*np.sin(2*np.pi*11927.31*t+1.97*np.sin(2*np.pi*831.19*t))
 envelope=np.where(t<.4037,.00012,np.where(t<.6941,1.31,.093))
 x={'fm_cluster_stagger':signals.stereo(l*envelope*g,r*np.roll(envelope,43)*g).astype('f4')}
 # Alternating sparse finite bipolar steps plus a log chirp, unsynchronized across channels.
 l=signals.log_sweep(t,883.19,21731.29,.23)*g;r=signals.log_sweep(t,19873.13,1741.79,.21)*g
 for p,w,v in [(1249,19,2.1),(13003,73,-1.8),(27881,131,.77),(39503,47,-2.7),(45917,23,1.3)]:
  l[p:p+w]+=v;l[p+w:p+2*w]-=.63*v;r[p+67:p+67+w]-=.79*v;r[p+67+w:p+67+2*w]+=.49*v
 x['bipolar_packet_chirp']=signals.stereo(l,r).astype('f4')
 np.savez(P/'inputs.npz',**x)
 plan={'worker_id':'078','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rate':rate,'block':173,'frames':n,'controls':{'fm_cluster_stagger':[57,89,9],'bipolar_packet_chirp':[91,34,15]},'events':True,'event':'host .75s Fatness90 Color95 Gain12','ceiling':'8x','complete_record':'All original samples retained including startup/tails. No fitted gain,offset,delay or normalization. Same inputs/controls/event for every candidate and64/128 references.','gates':{'rms_dbfs':-70,'peak_dbfs':-45,'worst10ms_dbfs':-55,'snr_db':60},'reference_policy':'64/128 same32frame finiteFIR clipper reference; qualify separately on EACH same input. Shared filter/compressor bias remains; not independent ideal. Failed convergence blocks quality claim.','input_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in x.items()},'inputs':sha256(P/'inputs.npz'),'recipe':sha256(A/'run.py'),'libraries':{k:sha256(v) for k,v in LIBS.items()},'host_source':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),'host_binary':sha256(Path('/private/tmp/fatstack-stable-island-final/host'))}
 write_json(A/'PLAN.json',plan); print('FROZEN',sha256(A/'PLAN.json'));sys.exit()
plan=json.loads((A/'PLAN.json').read_text());assert sha256(A/'run.py')==plan['recipe'];assert sha256(P/'inputs.npz')==plan['inputs']
rows=[];raw={}
for name,x in np.load(P/'inputs.npz').items():
 assert hashlib.sha256(x.tobytes()).hexdigest()==plan['input_hashes'][name]
 ys={};traces={}
 for k,lib in LIBS.items():
  assert sha256(lib)==plan['libraries'][k]
  ys[k],traces[k]=s.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,plan['rate'],plan['block'],plan['controls'][name],'8x',True)
  raw[name+'_'+k]=ys[k]
 # A separate fixed1x run uses identical original input and controls, not prior timing records.
 ys['1x'],_=s.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=LIBS['fixed']),x,48000,173,plan['controls'][name],'1x',True);raw[name+'_1x']=ys['1x']
 convergence=s.score(ys['128'],ys['64'],48000)
 rows.append({'name':name,'reference64_vs128':convergence,'reference_qualified':convergence['screen_pass'],'fixed1x_vs128':s.score(ys['128'],ys['1x'],48000),'candidates':{k:{'vs_fixed8x':s.score(ys['fixed'],ys[k],48000),'vs128':s.score(ys['128'],ys[k],48000),'trace':traces[k]} for k in ['043','041','059','bounded']}})
np.savez(P/'outputs.npz',**raw)
result={'worker_id':'078','question':'Fresh spectral geometry/event-position controller holdouts; same-input highreference qualification','kind':'experiment','status':'measured','method':'Native AppleARM64 actual SDK full-wrapper cold-start original stereo records. Two distinct diagnostic recipes, block173,8x ceiling, fixed host .75s automation. DSP Lab signals/provenance and existing Fatstack DSP Lab host/metric adapters. No generic additions.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')+' --freeze','/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')+' --render'],'scalar_results':{'complete_candidate_records':8,'preservation_passes':sum(v['vs_fixed8x']['screen_pass'] for r in rows for v in r['candidates'].values()),'qualified_reference_inputs':sum(r['reference_qualified'] for r in rows)},'cases':rows,'hashes':{'plan':sha256(A/'PLAN.json'),'recipe':sha256(A/'run.py'),'inputs':sha256(P/'inputs.npz'),'outputs':sha256(P/'outputs.npz'),**plan['libraries']},'conclusion':'All failed comparisons retained. Reference convergence is input-specific; quality claims require it and cannot establish independent ideal fidelity. No CPU/hardware/listening qualification.','limits':['Only48k/block173/8x tested; two recipes are not eight independent materials.','64/128 reference shares finite filtering and upstream compressor alias; convergence is limited necessary engineering qualification.','No screen waived; no fitting, deletion or level normalization.','Raw complete arrays stay local. No source/pin/device edits or CPU timings.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
