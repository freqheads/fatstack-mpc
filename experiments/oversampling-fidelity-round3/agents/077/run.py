from pathlib import Path
import json,sys,ctypes,hashlib
from types import SimpleNamespace
import numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent; ROOT=A.parents[3]; O=Path('/private/tmp/fatstack-r3-077'); plan=json.loads((A/'plan.json').read_text())
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
libs={k:Path('/private/tmp/fatstack-r3-guardband')/(k+'.dylib') for k in ['fixed','adaptive']}
refpath=Path('/private/tmp/fatstack-r2-003/reference.dylib'); ref=ctypes.CDLL(str(refpath));ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');ref.reference.argtypes=[ptr,fp,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
files=[A/'plan.json',Path(__file__),refpath,ROOT/'experiments/oversampling-near1x-round2/agents/003/reference.cpp',Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h'),Path('/private/tmp/fatstack-r3-guardband/src/LimiterIsland.h'),Path('/private/tmp/fatstack-stable-island-final/host'),*libs.values()]
hashes={str(p):sha256(p)for p in files};hashes['076_manifest_before']=sha256(ROOT/'experiments/oversampling-fidelity-round3/agents/076/manifest.json')
write_json(A/'pre-output-hashes.json',hashes)
raw={};rows=[];supp=[]
def render(k,x,rate,f):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=libs[k]),x,rate,128,[0,0,-6],f)[0]
def residual_phase(H,f,delay):return np.angle(H*np.exp(2j*np.pi*f*delay))
# Actual reference impulse, complete offline record; factor64 and128 convergence.
x=np.zeros(2048,dtype=np.float64);x[0]=.001;k=np.full(len(x),.9,dtype=np.float32);refs={}
for f in [64,128]:
 y=np.empty_like(x);ref.reference(x,k,y,len(x),f,128,.49);refs[f]=y;raw['reference'+str(f)]=y
refconv=study.score(np.column_stack([refs[128]]*2).astype('f4'),np.column_stack([refs[64]]*2).astype('f4'),48000)
# Dense analytical response of actual quantized candidate coefficients, paired-filter target.
header=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h').read_text();body=header.split('prototype={')[1].split('};')[0];h=np.array([float.fromhex(s.strip().rstrip('f'))for s in body.split(',')if s.strip()],dtype='f4')
for rate in plan['rates']:
 z=np.zeros((8192,2),dtype='f4');z[0]=[.001,.00071]
 for mode in libs:
  one=render(mode,z,rate,'1x');raw[f'{rate}_{mode}_one']=one
  for factor in [2,4,8]:
   y=render(mode,z,rate,str(factor)+'x');raw[f'{rate}_{mode}_{factor}']=y
   H=np.fft.rfft(y[:,0].astype(float))/np.fft.rfft(one[:,0].astype(float));nf=np.fft.rfftfreq(len(z));m=nf<=20/48
   db=20*np.log10(np.maximum(abs(H),1e-30));phase=np.angle(H)
   hh=h[::8//factor].astype(float)*(8//factor);grid=np.linspace(0,factor/2,65537);_,single=freqz(hh,worN=2*np.pi*grid/factor);sp=20*np.log10(np.maximum(abs(single),1e-30))
   row={'rate':rate,'mode':mode,'factor':factor,'physical_pass_end_hz':rate*20/48,'physical_stop_start_hz':rate*28/48,'actual_plugin_declared_pass_max_abs_db':float(abs(db[m]).max()),'actual_plugin_phase_relative_1x_rad':float(abs(phase[m]).max()),'individual_fir_pass_max_abs_db':float(abs(sp[grid<=20/48]).max()),'individual_fir_stop_max_db':float(sp[grid>=28/48].max()),'whole_raw_vs_1x':study.score(one,y,rate)}
   row['declared_pass']=bool(row['actual_plugin_declared_pass_max_abs_db']<=.01 and row['actual_plugin_phase_relative_1x_rad']<=.001);rows.append(row)
 # Reference response across physical-rate domain is same normalized filter; actual Float output.
 H=np.fft.rfft(refs[128])/.001;nf=np.fft.rfftfreq(len(refs[128]));m=nf<=.45;db=20*np.log10(np.maximum(abs(H),1e-30));phase=residual_phase(H,nf,128)
 rows.append({'rate':rate,'mode':'reference128','physical_qualified_end_hz':.45*rate,'max_abs_db_to_qualified_end':float(abs(db[m]).max()),'phase_after_analytical128_rad':float(abs(phase[m]).max()),'declared_pass':bool(abs(db[m]).max()<=.01 and abs(phase[m]).max()<=.001),'gain_at_20khz_db':float(np.interp(20000/rate,nf,db))if rate>40000 else None,'gain_at_049rate_db':float(np.interp(.49,nf,db)),'nyquist_gain_db':float(db[-1])})
rate=44100;n=8192;t=np.arange(n)/rate
for freq in plan['supplemental_44100']['frequencies_hz']+['fullband']:
 if freq=='fullband': z=np.random.default_rng(770441).uniform(-.001,.001,(n,2)).astype('f4')
 else:z=np.column_stack([.001*np.sin(2*np.pi*freq*t),.00071*np.cos(2*np.pi*freq*t)]).astype('f4')
 z[:1024]=0;z[6144:]=0;raw[str(freq)+'_input']=z
 for mode in libs:
  one=render(mode,z,rate,'1x');y=render(mode,z,rate,'8x');raw[str(freq)+'_'+mode+'_1x']=one;raw[str(freq)+'_'+mode+'_8x']=y
  row={'frequency_hz':freq,'mode':mode,'input_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'whole_raw_vs_1x':study.score(one,y,rate)}
  if freq!='fullband':
   # Secondary linear stationary projection, original full outputs above retained.
   idx=np.arange(2048,5632);basis=np.exp(-2j*np.pi*freq*idx/rate);H=np.dot(y[idx,0],basis)/np.dot(one[idx,0],basis);row.update(gain_db=float(20*np.log10(abs(H))),phase_relative_1x_rad=float(np.angle(H)));row['supplemental_pass']=bool(abs(row['gain_db'])<=.01 and abs(row['phase_relative_1x_rad'])<=.001)
  else:row['supplemental_pass']=row['whole_raw_vs_1x']['screen_pass']
  supp.append(row)
with audio_workspace()as tmp:
 p=tmp/'records.npz';np.savez(p,**raw);(O/'records.npz').write_bytes(p.read_bytes())
hashes['raw_records']=sha256(O/'records.npz');hashes['076_manifest_after']=sha256(ROOT/'experiments/oversampling-fidelity-round3/agents/076/manifest.json')
result={'worker_id':'077','question':'Amended physical-rate candidate and reference passband/phase qualification with frozen44.1k supplement','kind':'falsification_and_qualification','status':'complete','method':plan,'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],'hashes':hashes,'scalar_metrics':rows,'supplemental':supp,'reference64_vs128_impulse_convergence':refconv,'full_failures':{'declared_domain':[r for r in rows if not r['declared_pass']],'supplemental':[r for r in supp if not r['supplemental_pass']]},'conclusion':'Actual normalized candidate passband is rate-scaled, not fixed20kHz. Supplemental physical highband objectives must be assessed separately; all failures retained. Independent reference has its own near-Nyquist droop and128frame delay.','limitations':['Small-signal lowlevel diagnostic only; compressor controls0/0/-6 and128callbacks, not upstream nonlinear or automation qualification.','Reference is actual offline clipper ABI, not fullchain oracle; convergence here is only smallsignal impulse.','FFT/secondary stationary spectral estimates do not replace complete retained startup/tail records.','No CPU, listening, inaudibility, wholechain or hardware proof; criteria are engineering hypotheses, not approved hearing thresholds.','No076 rerender or manifest edit.'],'artifacts':{'runnable':str(Path(__file__)),'raw_records':str(O/'records.npz')}}
write_json(A/'result.json',result);print(json.dumps({'declared_fails':len(result['full_failures']['declared_domain']),'supp_fails':len(result['full_failures']['supplemental']),'supplemental':[{k:v for k,v in r.items()if k not in ['whole_raw_vs_1x','input_sha256']}for r in supp]},indent=2))
