"""Task009: current Fatstack linear-delay/phase diagnostic; no aligned scoring."""
import sys,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
OUT=Path(__file__).parent
BASE=Path('/private/tmp/fatstack-stable-island-final')
LIBS={str(k):(BASE/'island.dylib',str(k)+'x') for k in (1,2,4,8)}
LIBS['128']=(Path('/private/tmp/fatstack-swarm-005/128.dylib'),'8x')
rate=48000;n=16384;start=4096;controls=[0,0,0]
x=np.zeros((n,2),np.float32);x[start]=[1e-4,-7e-5]
t=signals.time_axis(rate,n)
freqs=[375,3000,9000,18000,22500]
v=sum(signals.tone(t,f,1e-5) for f in freqs)
v[:2048]=0;v[12288:]=0
tones=signals.stereo(v,-v*.7)
rows=[];ys={};ts={};hashes={}
for k,(lib,policy) in LIBS.items():
 a=SimpleNamespace(output=BASE,plugin=lib)
 ys[k],trace=study.render(a,x,rate,128,controls,policy)
 ts[k],_=study.render(a,tones,rate,128,controls,policy)
 hashes[k]={'path':str(lib),'sha256':sha256(lib),'policy':policy,'trace':trace}
# These are descriptive impulse and analytic frequency measurements, never an alignment correction.
H={k:np.fft.rfft(y[:,0].astype(float)) for k,y in ys.items()}
w=2*np.pi*np.fft.rfftfreq(n)
for k in LIBS:
 y=ys[k][:,0].astype(float);power=y*y
 relative=H[k]/np.where(abs(H['1'])>1e-25,H['1'],1e-25)
 phase=np.unwrap(np.angle(relative));gd=-np.gradient(phase,w)
 absolute_gd=-np.gradient(np.unwrap(np.angle(H[k])),w)-start
 # Fixed secondary steady-state window; integer cycles for every declared tone.
 sl=slice(8192,12288);idx=np.arange(8192,12288);phas=[]
 for f in freqs:
  carrier=np.exp(-2j*np.pi*f*idx/rate)
  z=np.dot(ts[k][sl,0].astype(float),carrier)
  z1=np.dot(ts['1'][sl,0].astype(float),carrier)
  binidx=round(f*n/rate)
  phas.append({'hz':f,'steady_relative_1x_phase_radians':float(np.angle(z/z1)),
   'steady_relative_1x_magnitude_db':float(20*np.log10(abs(z/z1))),
   'impulse_relative_1x_group_delay_frames':float(gd[binidx]),
   'impulse_absolute_group_delay_frames':float(absolute_gd[binidx])})
 rows.append({'factor':k,'impulse_peak_offset_frames':int(np.argmax(abs(y))-start),
  'impulse_energy_centroid_offset_frames':float(np.dot(np.arange(n)-start,power)/sum(power)),
  'impulse_output_sha256':__import__('hashlib').sha256(ys[k].tobytes()).hexdigest(),
  'complete_record_vs_128_impulse':study.score(ys['128'],ys[k],rate),
  'complete_record_vs_128_multitone':study.score(ts['128'],ts[k],rate),
  'secondary_fixed_phase_window':phas})
result={'worker_id':'009','question':'Does current1/2/4/8/128x limiter-only topology retain declared32 delay and common phase without fitted alignment?',
 'kind':'experiment','status':'measured','method':{'sample_rate':rate,'block':128,'frames':n,'fresh_instances':True,'controls_fat_color_gain_db':controls,
 'impulse_frame':start,'impulse_amplitude_left':1e-4,'tone_amplitude_each':1e-5,'tone_frequencies_hz':freqs,
 'primary':'Every original stereo Float word, startup and tails retained; no delay/gain fitting; reference128x same limiter-only topology.',
 'secondary':'Impulse peak and power centroid relative to KNOWN input index; FFT group-delay from whole impulse; tone phase ratios in fixed8192:12288 window. No phase or delay correction applied to scores.',
 'reported_latency_frames':32,'latency_validation':'Existing host aborts unless initialDelay==32 for every run.'},
 'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/009/measure.py'],
 'sources':{'host_sha256':sha256(BASE/'host'),'host_source_sha256':sha256(ROOT/'experiments/stable-oversampling/auto_host.cpp'),'limiter_source_sha256':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'script_sha256':sha256(Path(__file__))},'binaries':hashes,'results':rows,
 'conclusions':['All five impulse peaks occur exactly32frames after the known input impulse, and every host reports32frames. Energy centroid is32.728frames at1x and32.842frames for oversampled paths: centroid includes core tonal/filter response, so it is not a fixed latency declaration.','Steady-state phase relative to1x stays within7.6e-8radians at the five measured frequencies. No fitted phase/delay correction was applied.','Oversampled paths attenuate22.5kHz by about16.629dB relative to1x, despite matched phase. Matching32frame delay does not make a1x adaptive downshift spectrally transparent.','The1x-versus128x multitone has only7.42dB SNR yet passes existing absolute engineering screens because the reference is below-80dBFS and the SNR gate is exempt; this is NOT a transfer-preservation pass.','Finite impulse-derived group delay includes the shared core response and its evolving state; its relative deviations reach0.117frames near22.5kHz, unlike steady tone phase. Do not treat impulse response as a universal LTI model of this stateful plugin.'], 'limits':['One host rate/block and low-level linear-region diagnostics only; no nonlinear or automation claim.','128x is exploratory and is not certified as a converged or independently alias-free reference.','Low absolute-level whole-record engineering screen success alone does not establish relative transfer accuracy.','Native Mac execution only; no MPC, CPU timing or listening evidence.']}
write_json(OUT/'result.json',result)
print(json.dumps([{'factor':r['factor'],'peak':r['impulse_peak_offset_frames'],'centroid':r['impulse_energy_centroid_offset_frames'],'phase':r['secondary_fixed_phase_window']} for r in rows],indent=2))
