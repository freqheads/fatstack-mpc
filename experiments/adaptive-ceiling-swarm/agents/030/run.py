from pathlib import Path
import sys,json,shutil,subprocess
import numpy as np
from types import SimpleNamespace
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
R=Path(__file__).resolve().parents[4]; H=Path(__file__).parent; O=Path('/private/tmp/fatstack-swarm-030'); S=O/'src'
shutil.copytree(R/'mpc-skin/plugins/Fatstack/src',S,dirs_exist_ok=True)
p=S/'LimiterIsland.h'; s=p.read_text();s='#include <cstdio>\n'+s
needle='// Warm before current writes: all previous80 input/control frames must remain available.'
s=s.replace(needle,'''static FILE* trace=std::fopen("/private/tmp/fatstack-swarm-030/trace.bin","wb");
        for(int n=0;n<count;++n){double row[3]={left[n],right[n],double(knees[n])};std::fwrite(row,sizeof(double),3,trace);}std::fflush(trace);
        '''+needle);p.write_text(s)
c=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*c['defines'],*c['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-shared','-dynamiclib',str(S/'Fatstack.cpp'),*[v['path'] for v in c['objects']],'-o',str(O/'capture.dylib')]
subprocess.run(cmd,check=True,capture_output=True);shutil.copy('/private/tmp/fatstack-stable-island-final/host',O/'host')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as old
rows=[]; rate=48000; t=signals.time_axis(rate,16384)
for name,f,a in [('bassquiet',83,.005),('basshot',83,.5),('bassveryhot',83,3.),('midquiet',997,.005),('midhot',997,.5),('highquiet',13001,.005),('highhot',13001,.5)]:
 x=signals.tone(t,f,a);x[t<.02]=0;x[t>.28]=0;x=signals.stereo(x,-.37*x)
 y8,_=old.render(SimpleNamespace(output=O,plugin=O/'capture.dylib'),x,rate,128,[70,80,0],'8x')
 trace=np.fromfile(O/'trace.bin',dtype=np.float64).reshape(-1,3)
 y1,_=old.render(SimpleNamespace(output=O,plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')),x,rate,128,[70,80,0],'1x')
 # Whole-record features deliberately retain onset, tail and stereo maxima.
 slew=float(np.max(np.abs(np.diff(trace[:,:2],n=1,axis=0))/np.maximum(trace[1:,2:3],1e-12)))
 fft=np.fft.rfft(x.astype(float),axis=0);power=np.abs(fft)**2;hf=float(power[np.fft.rfftfreq(len(x))>.2].sum()/max(power.sum(),1e-30))
 m=old.score(y8,y1,rate)
 blocks=[]
 for start in range(0,len(trace)-160,128):
  z=trace[start:start+128];k=float(np.max(np.abs(np.diff(z[:,:2],n=1,axis=0))/np.maximum(z[1:,2:3],1e-12)))
  # Explicit secondary corresponding output window uses known32-frame latency, not fitted delay.
  e=y1[start+32:start+160].astype(float)-y8[start+32:start+160].astype(float)
  pk=float(np.max(np.abs(e)));rr=float(old.rms(e));bad=pk>10**(-45/20) or rr>10**(-70/20)
  blocks.append(dict(input_start=start,output_start=start+32,slew=k,safe=k<.1,residual_peak=pk,residual_rms=rr,unsafe_screen_subset=bad))
 
 rows.append(dict(probe=name,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),trace_sha256=sha256(O/'trace.bin'),frames=len(trace),raw_input_hf_ratio=hf,limiter_slew_knee_normalized=slew,limiter_peak_over_knee=float(np.max(np.abs(trace[:,:2])/trace[:,2:3])),spectrum_safe=hf<.001,slew_safe=slew<.1,unsafe_by_engineering_screen=not m['screen_pass'],metrics=m,secondary_blocks=blocks,secondary_slew_false_safe=sum(b['safe'] and b['unsafe_screen_subset'] for b in blocks)))
print([(r['probe'],r['limiter_slew_knee_normalized'],r['raw_input_hf_ratio'],r['unsafe_by_engineering_screen']) for r in rows])
write_json(H/'result.json',dict(worker_id='030',question='Does knee-normalized actual limiter-input first derivative below0.1 certify cheap1x?',kind='experiment',status='measured',method='Private actual production wrapper limiter observer trace;7 deterministic nonmusical stereo tones;48kHz/block128,16384frames,fresh instances,Fatness70 Color80 Gain0. Whole-record cold startup/tails, no gain/delay fitting. Diagnostic safe rules slew<.1 knee-normalized and raw input energy above.2Fs<.001; frozen before render, not approved hearing gates.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(H/'run.py')],build_command=cmd,hashes={'script':sha256(H/'run.py'),'staged_header':sha256(p),'capture_binary':sha256(O/'capture.dylib'),'baseline_header':sha256(R/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'current_fixed_binary':sha256(Path('/private/tmp/fatstack-stable-island-final/island.dylib'))},cases=rows,conclusions={'slew_false_safe':sum(r['slew_safe'] and r['unsafe_by_engineering_screen'] for r in rows),'secondary_block_slew_false_safe':sum(r['secondary_slew_false_safe'] for r in rows),'spectrum_false_safe':sum(r['spectrum_safe'] and r['unsafe_by_engineering_screen'] for r in rows)},limits=['Heuristic predictor falsification only, not generic DSP implementation or certificate.','1x vs8x contains filter-response difference as well as nonlinear aliasing: residual is not isolated alias energy, so false-safe is a fidelity-screen failure, not proven alias attribution.','No CPU measurements; instrumented trace incurs I/O and cannot be timed. Total CPU near1x objective unmet.','Small synthetic cohort, fixed controls, no transition, hardware or listening acceptance.','Secondary block derivative excludes the incoming boundary difference and FIR/control history; its false-safes reject that naive local rule, not a history-aware bound.','Whole-record0.1 rule selects no probe: zero whole-record false-safes is vacuous, not certification.','Actual alias-only attribution remains unresolved: reference8x is not ideal and1x removes filters.','No changes to003/029 or shared production source.']))
