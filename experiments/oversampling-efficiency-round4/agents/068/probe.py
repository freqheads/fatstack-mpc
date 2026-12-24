"""FATSTACK-specific latency audit; generic transport/signals/metrics remain DSP Lab."""
import json,hashlib
from pathlib import Path
import numpy as np
from dsp_lab import signals
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.waveform import compare
from dsp_lab.workspace import audio_workspace
ROOT=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-068')
BASE=Path('/private/tmp/fatstack-r3-post-balanced')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan={'frames':16384,'rates':[44100,48000],'blocks':[1,128,511],'factors':[0,1,2,3],'mix':[0,.5,1],'derivative_reason':'Unity Output trim replaces initial -36dB and mistaken -6dB trims for direct dry integer-delay identity; initial frozen captures retained separately.','controls_normalized':[2/3,0,0,.5,'factor/3',0,'mix'],'input':'signed stereo impulses at frames0/7 and8192/8199; left +0.1 right -0.07; zeros otherwise','policy':'Full stereo including startup and tails; no fit, normalization or trimming. Declared reference is zero-padded integer delay32; wrong-delay control31. Onset threshold1e-9 is descriptive only; peaks are descriptive and never an alignment fit.'}
(ROOT/'PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
records=[]; startup=[]
with audio_workspace() as scratch:
 for rate in plan['rates']:
  x=signals.generate('impulse',sample_rate=rate,seconds=plan['frames']/rate,level_db=-20).astype('<f4');x[:]=0
  pulse=signals.generate('impulse',sample_rate=rate,seconds=plan['frames']/rate,level_db=-20).astype('<f4')
  x[:,0]=pulse[:,0];x[7,1]=-.07;x[8192,0]=.1;x[8199,1]=-.07
  ref=np.zeros_like(x);ref[32:]=x[:-32]; wrong=np.zeros_like(x);wrong[31:]=x[:-31]
  for lib in ['adaptive','default']:
   for block in plan['blocks']:
    for factor in plan['factors']:
     wet=None
     for mix in [1,.5,0]:
      cmd=[STAGE/'host',BASE/(lib+'.dylib'),rate,block,factor,0,len(x),Path(scratch)/'trace.json',mix]
      y=render_float32(cmd,x)
      row={'lib':lib,'rate':rate,'block':block,'factor_index':factor,'mix':mix,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest(),'reported':json.loads((Path(scratch)/'trace.json').read_text())['latency'],'ref32_rms':float(rms(y-ref)),'wrong31_rms':float(rms(y-wrong)),'ref32_peak':float(np.max(np.abs(y-ref))),'channels':[]}
      for ch in range(2):
       z=np.abs(y[:,ch]); onset=np.flatnonzero(z>1e-9)
       row['channels'].append({'first_gt1e-9':int(onset[0]) if len(onset) else None,'peak_first_half':int(np.argmax(z[:8192])),'peak_second_half':8192+int(np.argmax(z[8192:])),'tail_final1024_peak':float(np.max(z[-1024:]))})
      if mix==0: row['full_waveform']=compare(ref,y,rate,offset=0)
      if mix==1: wet=y.copy()
      records.append(row)
     # Unsupported SDK bypass must leave the complete wet signal identical.
     cmd=[STAGE/'host',BASE/(lib+'.dylib'),rate,block,factor,1,len(x),Path(scratch)/'trace.json',1]
     by=render_float32(cmd,x)
     records.append({'lib':lib,'rate':rate,'block':block,'factor_index':factor,'bypass_requested':True,'wet_word_exact':bool(np.array_equal(by,wet)),'bypass_ref32_rms':float(rms(by-ref)),'output_sha256':hashlib.sha256(by.tobytes()).hexdigest()})
result={'worker':'068','question':'32frame reported versus measured latency audit','plan':plan,'plan_sha256':sha(ROOT/'PLAN.json'),'binary_sha256':{q:sha(BASE/(q+'.dylib')) for q in ['adaptive','default']},'host_sha256':sha(STAGE/'host'),'host_source_sha256':sha(ROOT/'host.cpp'),'probe_sha256':sha(__file__),'records':records,'limits':['Native existing binaries only; no SDK-default rebuild, device, CPU or listening claim.','No universal impulse/wet-phase delay inferred from a peak. FIR nominal group delay is distinct from nonlinear/filter wet phase.','44.1 kHz callback variation is retained; startup cannot be removed to certify dry or wet transparency.','SDK effSetBypass returns0 unsupported; host-managed bypass latency is outside this probe.','No generic implementation added: all reusable operations compose existing DSP Lab APIs; plugin-owned host ABI/control adapter adapted from round3/097.'],'commands':['clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I /Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework experiments/oversampling-efficiency-round4/agents/068/host.cpp -o /private/tmp/fatstack-r4-068/host','/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/068/probe.py'],'initial_build_failure':'clang++ default standard C++ include lookup lacked vector; explicit installed SDK libc++ include resolved it.','jobs_remaining':False}
(ROOT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(len(records),'records')
