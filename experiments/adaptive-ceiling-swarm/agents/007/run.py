import sys,json,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import harmonic_components,db,rms
from dsp_lab.provenance import sha256,write_json
R=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as old
A=Path(__file__).parent;rows=[];rate=48000;N=4096;k=997;start=49152
libs={'before32':Path('/private/tmp/fatstack-swarm-007/32.dylib'),'before64':Path('/private/tmp/fatstack-swarm-007/64.dylib'),'final64':Path('/private/tmp/fatstack-swarm-001/64.dylib'),'final8':Path('/private/tmp/fatstack-stable-island-final/island.dylib')}
for controls in ([0,0,0],[100,0,0],[100,0,12]):
 t=signals.time_axis(rate,start+N);v=signals.tone(t,rate*k/N,.5);x=signals.stereo(v,v*.79);outs={}
 for name,lib in libs.items():
  modes=('1x','8x') if name in ('before64','final8') else ('8x',)
  for mode in modes:
   y,_=old.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,rate,128,controls,mode)
   bins={}
   for order in (3,5,7,9):
    b=(order*k)%N;b=min(b,N-b)
    c=harmonic_components(y,rate*b/N,rate,start_frame=start,stop_frame=start+N,max_harmonics=1)
    bins[str(order)]={'fold_bin':b,'fold_frequency':rate*b/N,'peak_dbfs':db(abs(c[0])),'complex_real':float(c[0].real),'complex_imag':float(c[0].imag)}
   outs[name+'_'+mode]={'bins':bins,'steady_rms_dbfs':db(rms(y[start:])),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest()}
   if name=='before64' and mode=='1x':before=y
   if name=='before64' and mode=='8x':bef64=y
   if name=='final64':fin64=y
   if name=='final8' and mode=='1x':fin1=y
 rows.append({'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'outputs':outs,'full_record_before1_vs_before64':old.score(bef64,before,rate),'full_record_final1_vs_final64':old.score(fin64,fin1,rate)})
write_json(A/'result.json',{'worker_id':'007','question':'Distinguish compressor-generated alias from clipper alias in limiter-only topology','kind':'experiment','status':'measured','method':'Actual plugin adapter; private copied core and island bypass only softClip at both legacy/factor paths. Coherent 997/4096-cycle tone amplitude0.5;48k;128 callbacks;49152 warm frames then4096 diagnostic frames. Full-record scores retained separately. Folded odd harmonic projections use DSP Lab harmonic_components. Baseline Fatness0 comparison identifies compression-dependent preclip distortion.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python agents/007/run.py','private build.py reuses worker001 command replacing staging path001 with007'],'sources':{str(p):sha256(p) for p in [R/'mpc-skin/plugins/Fatstack/src/FatstackCore.h',R/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h',Path('/private/tmp/fatstack-swarm-007/64/FatstackCore.h'),Path('/private/tmp/fatstack-swarm-007/64/LimiterIsland.h')]},'binaries':{n:{'path':str(p),'sha256':sha256(p)} for n,p in libs.items()},'results':rows,'conclusions':['Preclip folded harmonics exist upstream of final soft clipping; exact values are retained below. Limiter-only high-factor reference shares the base-rate compressor and cannot certify overall anti-alias quality.','Fold bins from odd orders3/5/7/9 lie above Nyquist before folding at this fundamental. Coherent steady projections distinguish them from startup leakage.'],'limits':['High reference is exploratory same-topology64x, not high-rate compressor reference; no claim to measure alias-free compressor or audibility.','Finite float arithmetic/filter distortion may contribute to folded bins; Fatness0 baseline controls but does not uniquely separate every upstream node.','No CPU timings, ARM/hardware, music or listening. Only three synthetic controls. Whole record includes warmup and has no fitted gain/delay; steady spectral window is secondary.']})
