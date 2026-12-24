from pathlib import Path
import sys, ctypes, json, hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256, write_json
A=Path(__file__).resolve().parent
R=A.parents[3]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'))
import run_study as study
# Prospective adversary: impulse transfer at .49Fs plus anti-phase stereo
# HF gated crest through three actual knee settings. No fitted alignment.
N=8192; fs=48000; t=signals.time_axis(fs,N)
rows=[]; hashes={}; full=[]
for owner,symbol in [('020','cascade'),('021','cascade4'),('021','cascade8')]:
 p=Path('/private/tmp/fatstack-r2-'+owner+'/cascade.dylib')
 d=ctypes.CDLL(str(p)); f=getattr(d,symbol)
 f.argtypes=[np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')]*2+[ctypes.c_int,ctypes.c_float]
 hashes[str(p)]=sha256(p)
 for source in ['adapter.cpp','dsp-lab.patch']:
  hashes[owner+'/'+source]=sha256(A.parent/owner/source)
 def render(x,k):
  y=np.empty_like(x); f(x,y,len(x),k); return y
 x=np.zeros(N,np.float32);x[256]=.001
 hashes['input_impulse']=hashlib.sha256(x.tobytes()).hexdigest()
 y=render(x,.7); h=y[256:384].astype(float)/.001
 freq=np.array([1000,10000,20000,22500,23520])/fs
 transfer=np.exp(-2j*np.pi*freq[:,None]*np.arange(len(h)))@h
 corrected=transfer*np.exp(2j*np.pi*freq*32)
 mixes=[]
 for mix in [.25,.5,.75,1.]:
  z=(1-mix)+mix*corrected
  mixes.append({'wet':mix,'gain_db':(20*np.log10(abs(z))).tolist(),'phase_degrees':np.angle(z,deg=True).tolist()})
 dry=np.pad(x,(32,0))[:N]
 rows.append({'owner':owner,'symbol':symbol,'impulse_peak':int(np.argmax(abs(y))),'expected_peak':288,'dc_sum':float(h.sum()),'symmetry_max_error':float(np.max(abs(h[:65]-h[:65][::-1]))),'frequency_hz':(freq*fs).tolist(),'wet_gain_db':(20*np.log10(abs(corrected))).tolist(),'delay_corrected_phase_degrees':np.angle(corrected,deg=True).tolist(),'mixes':mixes,'whole_impulse_vs_delay':study.score(np.column_stack([dry,-dry]),np.column_stack([y,-y]),fs)})
 for knee in [.1,.7,.99]:
  # Intentionally difficult nonstationary HF, no source music.
  x=(signals.tone(t,fs*1967/4096,.9)+signals.tone(t,fs*1801/4096,.65)).astype(np.float32)
  x[:513]=0;x[4096:4609]=0;x[-1024:]=0
  x*=np.where((np.arange(N)//257)%2,.2,1).astype(np.float32)
  hashes['input_hf']=hashlib.sha256(x.tobytes()).hexdigest()
  y=render(x,knee); yn=render(-x,knee)
  dry=np.pad(x,(32,0))[:N]
  # Fixed documented32delay, no gain/latency fit; this is a filter/clip
  # change diagnostic, not a requested preservation verdict against raw1x.
  full.append({'owner':owner,'symbol':symbol,'knee':knee,'finite':bool(np.isfinite(y).all()),'odd_symmetry_max':float(np.max(abs(y+yn))),'wet_peak':float(np.max(abs(y))),'half_wet_peak':float(np.max(abs(.5*(dry+y)))),'whole_halfwet_vs_delayed_dry':study.score(np.column_stack([dry,-dry]),np.column_stack([.5*(dry+y),-.5*(dry+y)]),fs)})
prior={}
for o in ['020','021']:
 p=A.parent/o/'result.json'; q=json.loads(p.read_text()); prior[o]={'sha256':sha256(p),'conclusion':q['conclusion']}
result={'worker_id':'069','question':'Independent new multistage passband/phase/dry-wet32delay and HF knee-control adversary','kind':'experiment','status':'measured_isolated_native_replication_and_new_adversary','method':'Actual existing020/021dylibs,32sample declared delay, impulse transfer and synthetic gatedHF two-tone with three knees. Transfer only computed from complete finite impulse response, no fitted delay/gain. Full8192frame stereo scores include start, gaps and tails; drywet algebra is an analytical adapter, not actual wrapper Mix implementation. Target declared before render in recipe.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':dict(hashes,recipe=sha256(A/'run.py')),'scalar_results':{'impulse_transfer':rows,'hf_controls':full},'retained_failures':prior,'limits':['Native AppleARM64 isolated clipper; not full-wrapper or MPC.','No CPU timing, hardware/listening, adaptation/state or full-plugin HFcontrol proof.','Drywet only covers analytical equal-power-independent linear amplitude mix with declared32delay.','No new independent alias reference; prior preservation and reference failures retained.'],'conclusion':'See measured transfer:32frame peak and linear phase do not establish flat drywet response. HF attenuation remains; prior old-factor preservation failures remain blockers. No promotion.'}
write_json(A/'result.json',result)
print(json.dumps([{'id':r['owner']+'/'+r['symbol'],'peak':r['impulse_peak'],'wet_db':r['wet_gain_db'],'phase_deg':r['delay_corrected_phase_degrees'],'halfwet_db':r['mixes'][1]['gain_db']} for r in rows]))
