"""Independent no-fit linear-response check; synthetic diagnostics only."""
import ctypes,sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import rms,db
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
D=Path('/private/tmp/fatstack-swarm-001/diagnostic.dylib')
dll=ctypes.CDLL(str(D));p=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');dll.probe.argtypes=[p,p,ctypes.c_int,ctypes.c_int]
N=4096;rate=48000; total=3*N; A=.001
report={'worker_id':'006','question':'Independent linear invariance and near-Nyquist transfer at actual1/2/4/8 and exploratory32/64','kind':'experiment','status':'measured','method':'48kHz synthetic .001-peak coherent sine burst,4096 active samples with4096 silence before and after. Full-record no fitted gain/delay; analytic unity pure32-sample-delay linear expectation. Secondary settled transfer uses central2048 samples, known frequency and fixed delay only. Actual full wrapper compared to own1x; isolated actual Path binary excludes core compressor. Factor1 isolated expectation is analytic only, actual factor1 tested through wrapper.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/006/linear.py'],'binary_hashes':{str(D):sha256(D)},'source_hashes':{'recipe':sha256(Path(__file__)),'LimiterIsland.h':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h')},'isolated':[],'full_wrapper':[]}
for bin_ in (85,1365,1802,1966,2032):
 t=signals.time_axis(rate,total); x=np.zeros(total,dtype=np.float64);x[N:2*N]=signals.tone(t[N:2*N],rate*bin_/N,A)
 ideal=np.zeros_like(x);ideal[32:]=x[:-32]
 row={'frequency_hz':rate*bin_/N,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'factors':{}}
 # Constant knee=.7 in original probe; amplitude far below knee at all factors.
 for f in (2,4,8,32,64):
  y=np.empty_like(x);dll.probe(x,y,total,f)
  seg=slice(N+1024,N+3072);ph=2*np.pi*bin_*(np.arange(total)[seg]-32)/N
  z=y[seg];gain=2*np.mean(z*np.sin(ph))/A;quad=2*np.mean(z*np.cos(ph))/A
  row['factors'][str(f)]={'whole_error_rms_dbfs':db(rms(y-ideal)),'whole_error_peak_dbfs':db(float(np.max(abs(y-ideal)))),'whole_output_rms_dbfs':db(rms(y)),'secondary_settled_unity_gain_db':db(float(np.hypot(gain,quad))),'secondary_settled_phase_error_radians':float(np.arctan2(quad,gain))}
 report['isolated'].append(row)
 # Real plugin includes core transfer; do not call pure-delay ideal its expectation.
 stereo=signals.stereo(x,x*.79).astype(np.float32);out={}
 for f in (1,2,4,8,32,64):
  lib=Path('/private/tmp/fatstack-stable-island-final/island.dylib') if f<=8 else Path(f'/private/tmp/fatstack-swarm-001/{f}.dylib')
  report['binary_hashes'][str(lib)]=sha256(lib)
  args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib)
  out[f],trace=study.render(args,stereo,rate,128,[0,0,0],f'{f}x' if f<=8 else '8x')
  report['full_wrapper'].append({'frequency_hz':rate*bin_/N,'factor':f,'controls_fat_color_gain':[0,0,0],'full_record_vs1x':study.score(out[1],out[f],rate),'trace':trace})
report['conclusions']=['Oversampled linear filter transfer is not the analytic delayed-unity expectation near Nyquist;32x/64x same-bias convergence cannot certify ideal fidelity.','This separates isolated FIR/clipper linear transfer from full wrapper differences to1x; all records retain onset and tails.']
report['limits']=['Single sample rate; five synthetic tones; .001 peak only; no timing, actual hardware, listening or music.','Analytic unity-delay expectation tests desired bandwidth preservation, not the designed FIR response. Full plugin has intentional core tonal processing; only isolated Path is tested against unity.','Existing diagnostic binary and high-factor builds reused with hashes; provenance/build source in worker001 report; no independent rebuild.','Full wrapper secondary frequencies may not be purely linear due to core behavior; compared against identical controls1x rather than asserted analytic identity.']
write_json(Path(__file__).with_name('result.json'),report)
for r in report['isolated']:
 print(r['frequency_hz'],{k:round(v['secondary_settled_unity_gain_db'],4) for k,v in r['factors'].items()})
