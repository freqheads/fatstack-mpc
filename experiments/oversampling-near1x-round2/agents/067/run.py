from pathlib import Path
import sys,importlib.util,json,difflib,hashlib
import numpy as np
from types import SimpleNamespace
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-067');SH=OUT/'dsp-lab';MOD=SH/'src/dsp_lab/diagnostic_render.py'
MOD.parent.mkdir(parents=True,exist_ok=True)
MOD.write_text('''"""Explicit raw Float32 diagnostic transport; never use for ordinary finite audio."""\nimport subprocess\ndef render_float32_diagnostic(command,source):\n    """Allow nonfinite source/output, validate nonempty stereo shape/bytecount.\n    Preserves all Float words. Return array without filtering/fitting. Exceptions\n    propagate; process is synchronous; no timing or allocation within plugin.\n    """\n    import numpy as np\n    x=np.asarray(source,dtype='<f4')\n    if x.ndim!=2 or x.shape[1]!=2 or not len(x):raise ValueError('stereo input required')\n    raw=subprocess.run([str(a) for a in command],input=x.tobytes(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout\n    if len(raw)!=x.size*4:raise ValueError('output bytecount mismatch')\n    return np.frombuffer(raw,dtype='<f4').reshape(x.shape)\n''')
spec=importlib.util.spec_from_file_location('raw',MOD);raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
libs={'cmsis_lut_plateau':Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib'),'cmsis_std':Path('/private/tmp/fatstack-r2-composed/cmsis-std/auto.dylib'),'released':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')}
# Frozen pathological numeric records: all8192 frames include startup and4096 recovery frames.
n=8192;t=signals.time_axis(48000,n);base=signals.stereo(signals.tone(t,997,.1),signals.tone(t,1301,.07)).astype('f4');cases={}
for name,value in [('million',1e6),('large20',1e20),('large30',1e30),('maxfloat',np.finfo('f4').max)]:
 x=base.copy();x[:256]=0;x[512:768,0]=value;x[512:768,1]=-value;x[768:4096]=0;cases[name]=x
x=base.copy();x[:256]=0;x[512:768]=np.array([np.nan,np.inf],dtype='f4');x[768:1024]=np.array([-np.inf,np.nan],dtype='f4');x[1024:4096]=0;cases['nonfinite_burst']=x
x=base.copy();x[:4096]=np.nextafter(np.float32(0),np.float32(1));cases['subnormal_recovery']=x
rows=[];captures={}
for name,x in cases.items():
 for policy in ['1x','2x','4x','8x']:
  outputs={}
  for label,lib in libs.items():
   if label=='released' and policy!='1x':continue
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib)
   trace=OUT/(name+'-'+policy+'-'+label+'.json');cmd=study.command(args,'render',48000,37,[90,95,36],policy,False,n)+[str(trace)]
   y=raw.render_float32_diagnostic(cmd,x);outputs[label]=y;captures[name+'_'+policy+'_'+label]=y
   rows.append(dict(record=name,policy=policy,library=label,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_sha256=hashlib.sha256(y.tobytes()).hexdigest(),input_nonfinite=int((~np.isfinite(x)).sum()),output_nonfinite=int((~np.isfinite(y)).sum()),peak=float(np.max(np.abs(y.astype(float)))),recovery_nonzero=int(np.count_nonzero(y[4096:])),trace=json.loads(trace.read_text())))
  a=outputs['cmsis_std'];b=outputs['cmsis_lut_plateau'];rows[-1]['lut_vs_std']=study.score(a,b,48000) if np.isfinite(a).all() and np.isfinite(b).all() else {'screen_pass':False,'reason':'nonfinite_output'}
  if policy=='1x':rows[-1]['integrated_vs_released_unequal_words']=int(np.count_nonzero(b.view('u4')!=outputs['released'].view('u4')))
  if name=='nonfinite_burst':
   clean=np.where(np.isfinite(x),x,0).astype('f4');trace=OUT/('clean-'+policy+'.json');args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=libs['cmsis_lut_plateau']);cleanout=raw.render_float32_diagnostic(study.command(args,'render',48000,37,[90,95,36],policy,False,n)+[str(trace)],clean)
   rows[-1]['nonfinite_vs_zero_sanitization_unequal_words']=int(np.count_nonzero(b.view('u4')!=cleanout.view('u4')))
np.savez(OUT/'raw-records.npz',**captures)
# Generic API negative shape guard and ordinary finite identity renderer proof.
try:raw.render_float32_diagnostic(['cat'],np.zeros((4,1),'f4'));raise AssertionError('shape guard absent')
except ValueError:pass
z=np.array([[0,np.nan],[np.inf,-np.inf]],dtype='f4');assert np.array_equal(raw.render_float32_diagnostic(['cat'],z).view('u4'),z.view('u4'))
doc=SH/'docs/api/diagnostic_render.md';doc.write_text('render_float32_diagnostic(command,source): explicit nonfinite diagnostic-only subprocess Float32 stereo transport. Allows NaN/Inf both ways and preserves signed zero/payload bits; validates shape/bytecount, propagates subprocess errors, captures stderr separately. Never silently replaces standard render_float32 finite validation. Tests: shape rejection, cat raw bit preservation, actual plugin diagnostic panel. No clocks. Example: pass a stereo numeric array to an explicit renderer command. Allocation/transport outside realtime processing; no ownership retained after return. Full package suite not run.\n')
patch=''
for p in [MOD,doc]:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+p.relative_to(SH).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
summary={'rendered_records':len(rows),'nonfinite_output_records':sum(bool(r['output_nonfinite']) for r in rows),'lut_vs_std_screens':sum(r.get('lut_vs_std',{}).get('screen_pass',False) for r in rows),'lut_vs_std_cases':24,'off_exact_vs_released':sum(r.get('integrated_vs_released_unequal_words',-1)==0 for r in rows),'nonfinite_input_zero_equivalence':sum(r.get('nonfinite_vs_zero_sanitization_unequal_words',-1)==0 for r in rows)}
r=dict(worker_id='067',question='Integrated CMSIS/LUT huge finite +36Gain and nonfinite containment',kind='experiment',status='measured',method='NativeAppleARM64 wholeSDK, six complete8192frame stereo numeric records,48k/block37,Gain+36/Fat90/Color95, all1/2/4/8ceilings. StandardtanhCMSISsamegraph and released1x references. No trimming/fitting; rawmetadata/captureslocal. Explicit privateDSP Lab diagnostic transport permitsnonfinite input/output without weakeningnormalAPI.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__))],scalar_results=summary,cases=rows,hashes={str(p):sha256(p) for p in [Path(__file__),MOD,doc,OUT/'raw-records.npz',*libs.values()]},conclusion='Finite containment tested independently of fidelity; retain every failed whole-record screen. See scalar summary and per-record results.',limits=['Native finitecohort notallFloat/platform proof; actualMPC/listening/CPU untested.','FinalOutputtrim0 perhost;Gain+36 only. Full AutoGain/Mix/UI/state stress separate.','Outputsanitization can hide internalNaNs; no internalstate instrumentation or perstagefiniteproof.','Differentlegacyoversamplingtopology not compared as waveformoracle; onlyreleased1xexact comparison appropriate.','No promotion or production changes.'],candidate_path=str(libs['cmsis_lut_plateau']))
write_json(HERE/'result.json',r);print(json.dumps(summary))
