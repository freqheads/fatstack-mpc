from pathlib import Path
import sys,json,subprocess,hashlib,platform
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-071')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
s=(R/'experiments/adaptive-oversampling/host.cpp').read_text()
a='if(events&&!eventDone&&cursor>=std::size_t(rate*3/4)){fat=90;color=95;gain=12;controls();eventDone=true;}'
b='''if(events&&cursor%113==0){unsigned k=unsigned(cursor/113);fat=float((k*73)%101);color=float((k*41+17)%101);gain=float(int((k*29)%73)-36);controls();e->setParameter(e,0,float((k*19)%37)/36.f);}'''
assert a in s;s=s.replace(a,b).replace('if(events&&cursor<rate*3/4)n=std::min(n,rate*3/4-cursor);','if(events)n=std::min(n,113-cursor%113);')
(O/'host.cpp').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I'+str(get_include()),str(O/'host.cpp'),'-o',str(O/'host')]
subprocess.run(cmd,check=True,capture_output=True)
libs={k:Path('/private/tmp/fatstack-r2-'+k+'/auto.dylib') for k in ('041','043','059')};rows=[];inp=[]
for name in ('heldout_burst','heldout_sweep'):
 n=16813;t=signals.time_axis(48000,n)
 if name=='heldout_burst':
  a=signals.normal_noise(.27,n,seed=71073)*(np.remainder(t,.037)<.019)+signals.tone(t,12871,.17)
 else:a=signals.log_sweep(t,63,21013,.53)
 x=signals.stereo(a,-np.roll(a,7)*.73).astype(np.float32);x[:257]=0;x[-2003:]=0;inp.append(hashlib.sha256(x.tobytes()).hexdigest())
 for f in ('1x','2x','4x','8x'):
  outs={}
  for block in (37,128):
   for k,p in libs.items():
    y,tr=study.render(SimpleNamespace(output=O,plugin=p),x,48000,block,[0,17,-36],f,True);outs[k,block]=y
   for k in ('041','059'):
    m=study.score(outs['043',block],outs[k,block],48000)
    rows.append(dict(input=name,input_sha256=inp[-1],factor=f,block=block,reference='043',candidate=k,metrics=m))
  for k in libs:rows.append(dict(input=name,input_sha256=inp[-1],factor=f,reference='37',candidate=k,comparison='callback37_vs128',metrics=study.score(outs[k,37],outs[k,128],48000)))
results=dict(worker_id='071',question='Rapid Fatness/Color/Gain/Output automation and changing knee metadata in current043/041 and059 full wrappers',kind='experiment',status='complete',method='Native Apple ARM64 actual SDK VST2 full-wrapper rendering. New synthetic numeric burst and sweep; controls at exact113frame boundaries across37/128callbacks. Fatness=(k*73)%101;Color=(k*41+17)%101;Gain=(k*29)%73-36dB;Output=-24+(k*19)%37dB. All original startup/attacks/tails retained. Changing Color exercises knee; no fitted delay/gain/normalization. Preservation thresholds unchanged.',commands=[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(H/'run.py')]],hashes={'recipe':sha256(Path(__file__)),'host_source':sha256(O/'host.cpp'),'host_binary':sha256(O/'host'),**{k:sha256(p) for k,p in libs.items()}},scalar_results={'comparisons':len(rows),'screens_pass':sum(r['metrics']['screen_pass'] for r in rows),'exact':sum(r['metrics']['unequal_float_words']==0 for r in rows)},cases=rows,conclusion='See scalar results and retained per-case failures; no optimization or promotion.',limits=['No CPU timing, hardware or listening claims.','Callback comparison uses same exact automation timeline, but native control cadence may remain callback dependent; earlier058 failures remain valid.','043 is same-topology current reference, not independent fidelity oracle; no improvement-over1x claim.','No reusable generic code introduced; shared DSP Lab signals/host/provenance/metrics reused.'])
write_json(H/'result.json',results);print(results['scalar_results'])
