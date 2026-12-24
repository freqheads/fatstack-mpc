"""Retained prospective-host stress profiles against newly qualified conditional reference."""
from pathlib import Path
import ctypes,datetime,hashlib,importlib.util,json,subprocess,sys,shutil
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-promotion-rate-panel-observer')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
assert not T.exists()and not(A/'observer-PLAN.json').exists(),'Fresh stage required'
T.mkdir();source=T/'observer-core';shutil.copytree('/private/tmp/fatstack-r4-transparency-holds/support/src',source)
# The optimized candidate deliberately substitutes signed-one hotness proxies for
# deferred legacy waveform values. An audio observer must use the canonical law.
p=source/'FatstackCore.h';text=p.read_text();proxy='''b[ch][n]=limitAwake?(
#ifdef FATSTACK_LIMITER_ISLAND
                    limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? std::copysign(1.0,a[ch][n]) :
#endif
                    fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee)):a[ch][n];''';assert text.count(proxy)==1
p.write_text(text.replace(proxy,'b[ch][n]=limitAwake?fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee):a[ch][n];'))
include=Path('/private/tmp/fatstack-r4-noise-package/wheel-venv/lib/python3.13/site-packages/dsp_lab/include');host=Path('/private/tmp/fatstack-r4-prospective-host-final/host');refpath=Path('/private/tmp/fatstack-promotion-fixed-response-reference/reference.dylib')
libraries={'released1x':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'),'adaptive':Path('/private/tmp/fatstack-r4-noise-package/wheel-support-adaptive-off.dylib'),'fixed':Path('/private/tmp/fatstack-r4-noise-package/wheel-support-fixed-off.dylib')}
profiles={'biased_hf_polarity':'060','automation_startup_tail':'061'};recipes={}
for name,worker in profiles.items():
 path=R/'experiments/oversampling-efficiency-round4/agents'/worker/'recipe.py';spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);recipes[name]=(m,path)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(source),'-I'+str(include),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-dynamiclib',str(A/'capture.cpp'),'-o',str(T/'capture.dylib')]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),observer_policy='Remove signed-one deferred-waveform hotness proxy only in the separate reference observer; candidate binaries unchanged. Require word-exact release1x anchor to validate complete actual observer output.',objective='Generalize newly qualified conditional limiter reference to retained unseen-for-this-reference rate/event stress cases; exact observer anchoring required before interpreting scores.',rates=[8000,44100,48000,96000],blocks=[128,511],profiles=list(profiles),controls='Fatness65 Color60 Gain0 Output0 Mix100 AGoff; Color event calendar exact from original prospective host; initial controls/calendar must match readbacks.',input='Original16397-frame retained recipes plus1536 exact-zero INPUT samples. No original frame removed. New actual upstream observer captures; separate1x release/core delayed32 exact-word anchor must pass before reference interpretation.',reference='Qualified fixedGaussian sigma32/cutoff.49 support512,64x Double clip law. Reference drains480 known-zero preclip frames beyond extended actual upstream. Declared leading480zeros for product32 delay. No fit/trim/normalization.',reference_accuracy='Repeat32xvs64x and512vs1024support32 convergence on every new observed stream. Require unchanged engineering screen; otherwise mark unqualified for that case.',gates='Existing study.score; comparative RMS improvement over1x is a measurement, not a listening gate. Failures retained, no candidate changes or promotion in this panel.',locks=dict(runner=sha256(Path(__file__)),capture_source=sha256(A/'capture.cpp'),core_sources={str(p):sha256(p)for p in source.iterdir()if p.is_file()},host=sha256(host),reference=sha256(refpath),libraries={k:sha256(p)for k,p in libraries.items()},recipes={k:sha256(p)for k,(m,p)in recipes.items()}),command=cmd,limits=['Retained stress profiles, not new blind holdouts or real program material.','Native off-contraction wrapper only; no device/ARM/listening/CPU result.','Reference is conditional on actual base-rate upstream; wanted passband response remains separate.'])
write_json(A/'observer-PLAN.json',plan);result=dict(status='running',plan_sha256=sha256(A/'observer-PLAN.json'),cells=[])
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
try:
 q=subprocess.run(cmd,capture_output=True,text=True);result['build']=dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr);assert q.returncode==0,q.stderr
 dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');cap=ctypes.CDLL(str(T/'capture.dylib'));cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,dp];cap.capture.restype=None
 ref=ctypes.CDLL(str(refpath));ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double];ref.reference.restype=None
 oldcap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');oldcap.postgain.restype=ctypes.c_float;post=np.float32(oldcap.postgain())
 def reference(c,support,factor,extra=480):
  n=len(c)+extra;k=np.ascontiguousarray(np.pad(c[:,2],(0,extra),mode='edge'),np.float32);y=np.empty((n,2))
  for ch in range(2):
   x=np.ascontiguousarray(np.pad(c[:,ch],(0,extra)));o=np.empty(n);ref.reference(x,k,o,n,factor,support,.49);y[:,ch]=o
  return(y*post).astype(np.float32)
 with audio_workspace()as work:
  for profile,(module,path)in recipes.items():
   for rate in plan['rates']:
    original=module.workload(rate)[0];x=np.pad(original,((0,1536),(0,0)));events=profile=='automation_startup_tail'
    for block in plan['blocks']:
     row=dict(profile=profile,rate=rate,block=block,input_sha256=digest(x),outputs=[],status='running');result['cells'].append(row)
     c=np.empty((len(x),8));cap.capture(x,len(x),rate,block,int(events),c);row['capture_sha256']=digest(c);assert np.all(c[:,3]==1)
     anchor=np.pad(c[:,4:6].astype(np.float32),((32,0),(0,0)))[:len(x)];outputs={}
     for label,binary in libraries.items():
      for ceiling in ([1]if label=='released1x'else[1,8]):
       command=[str(host),str(binary),str(rate),str(block),str(ceiling),str(int(events)),str(len(x)),str(work/'trace.json')];y=render_float32(command,x);trace=json.loads((work/'trace.json').read_text());outputs[(label,ceiling)]=y
       row['outputs'].append(dict(label=label,ceiling=ceiling,command=command,trace=trace,output_sha256=digest(y)))
     row['anchor']={label:study.score(anchor,outputs[(label,1)],rate)for label in libraries}
     if not all(v['unequal_float_words']==0 for v in row['anchor'].values()):
      row['status']='observer_anchor_failed_reference_not_interpretable';write_json(A/'observer-result.json',result);print(profile,rate,block,row['status'],flush=True);continue
     r64=reference(c,512,64);r32=reference(c,512,32);long=reference(c,1024,32,extra=992)
     # Long has exactly512 more frames; retain full original/extension with declared padding.
     row['convergence']=dict(factor=study.score(r64,r32,rate),support=study.score(long,np.pad(r32,((512,0),(0,0))),rate))
     row['reference_qualified']=all(v['screen_pass']for v in row['convergence'].values());row['reference_sha256']=digest(r64)
     row['quality']={label:study.score(r64,np.pad(outputs[(label,ceiling)],((480,0),(0,0))),rate)for label,ceiling in [('released1x',1),('adaptive',8),('fixed',8)]}
     row['rms_improvement_over1x_db']=row['quality']['released1x']['residual_rms_dbfs']-row['quality']['adaptive']['residual_rms_dbfs'];row['status']='complete'
     write_json(A/'observer-result.json',result);print(profile,rate,block,'qualified',row['reference_qualified'],'improvement',round(row['rms_improvement_over1x_db'],3),flush=True)
 result['capture_binary_sha256']=sha256(T/'capture.dylib');result['status']='complete_with_retained_limits';result['summary']=dict(cells=len(result['cells']),observer_anchor_failures=sum(c['status']!='complete'for c in result['cells']),reference_qualified=sum(c.get('reference_qualified',False)for c in result['cells']),improved_qualified=sum(c.get('reference_qualified',False)and c.get('rms_improvement_over1x_db',0)>0 for c in result['cells']))
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'observer-result.json',result)
