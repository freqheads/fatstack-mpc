from pathlib import Path
import sys,json,shutil,subprocess,hashlib,difflib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
A=Path(__file__).resolve().parent; R=A.parents[3]; P=Path('/private/tmp/fatstack-r2-068'); P.mkdir(exist_ok=True)
SH=P/'dsp-lab'; H=SH/'src/dsp_lab/include/dsp_lab/finite_diagnostic.hpp';H.parent.mkdir(parents=True,exist_ok=True)
H.write_text('''#pragma once
#include <cmath>
#include <cstdlib>
#include <cstddef>
namespace dsp_lab { namespace diagnostic {
// Diagnostic-only strict checkpoint. Abort, never sanitize or change FP flags.
template<class T> inline void requireFinite(const T* x,std::size_t n) {for(std::size_t i=0;i<n;++i)if(!std::isfinite(x[i]))std::abort();}
}}
''')
D=SH/'docs/api/finite_diagnostic.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('requireFinite<T>(const T* samples,size_t count): diagnostic-only read-only finite checkpoint. Finite samples and signed zeros unchanged; no ownership/allocation/latency/FP-policy changes. Null allowed only for count0; otherwise readable range required. NaN/Inf abort process, never sanitize. Not a production limiter. Actual integrated upsample/preclip/postclip/downsample/capture checkpoints exercised by068; library full suite/package tests not run.\n')
shutil.copytree('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/src',P/'src',dirs_exist_ok=True)
p=P/'src/LimiterIsland.h';before=p.read_text();after=before.replace('#include <array>','#include <dsp_lab/finite_diagnostic.hpp>\n#include <array>')
after=after.replace('up[c].process(in.data(),hi.data(),std::size_t(count));','up[c].process(in.data(),hi.data(),std::size_t(count));\n                dsp_lab::diagnostic::requireFinite(hi.data(),std::size_t(count*factor));')
after=after.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','dsp_lab::diagnostic::requireFinite(hi.data(),std::size_t(count*factor));\n                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));\n                dsp_lab::diagnostic::requireFinite(output[c].data(),std::size_t(count));')
after=after.replace('automatic(left,right,knees,count);','dsp_lab::diagnostic::requireFinite(left,std::size_t(count));dsp_lab::diagnostic::requireFinite(right,std::size_t(count));dsp_lab::diagnostic::requireFinite(knees,std::size_t(count));dsp_lab::diagnostic::requireFinite(gains,std::size_t(count));\n        automatic(left,right,knees,count);')
p.write_text(after);(A/'instrumentation.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
entry=next(c for c in json.loads((R/'experiments/oversampling-near1x-round2/coordinator/results/composed-quality.json').read_text())['cases'] if c['name']=='cmsis-lut-plateau')
cmd=[v.replace('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/',str(P)+'/') for v in entry['build_command']];cmd.insert(1,'-I'+str(SH/'src/dsp_lab/include'));subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as s
libs={'instrumented':P/'auto.dylib','candidate':Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib'),'std':Path('/private/tmp/fatstack-r2-composed/cmsis-std/auto.dylib')}
n=8192;t=signals.time_axis(48000,n);base=signals.stereo(signals.tone(t,997,.1),signals.tone(t,1301,.07)).astype('f4');cases={}
# Frozen numeric adversaries include startup, full support and long recovery.
for name,v in [('min_subnormal',np.nextafter(np.float32(0),np.float32(1))),('max_subnormal',np.nextafter(np.float32(np.finfo('f4').tiny),np.float32(0))),('min_normal',np.float32(np.finfo('f4').tiny))]:
 x=np.zeros((n,2),'f4');x[256:2048,0]=v;x[256:2048,1]=-v;x[4096:]=base[4096:];cases[name]=x
for name,level in [('below_knee',np.nextafter(np.float32(.9),np.float32(0))),('at_knee',np.float32(.9)),('above_knee',np.nextafter(np.float32(.9),np.float32(1)))]:
 x=np.zeros((n,2),'f4');x[256:2048,0]=level;x[256:2048,1]=-level;x[2048:4096]=level*((-1.)**np.arange(2048))[:,None];x[4096:]=base[4096:];cases[name]=x
for name,offset in [('phase0',0),('phase1',1),('phase31',31),('phase63',63)]:
 x=np.zeros((n,2),'f4');idx=np.arange(1024);x[256+offset:1280+offset,0]=1.5*((-1.)**idx);x[256+offset:1280+offset,1]=1.5*((-1.)**(idx+1));x[2048+offset]=[8,-8];x[4096:]=base[4096:];cases[name]=x
# Internal checkpoint response on huge finite signal, previous067 output containment insufficient.
x=base.copy();x[:4096]=0;x[512:768]=[np.finfo('f4').max,-np.finfo('f4').max];cases['maxfinite_internal']=x
rows=[];raw={}
for name,x in cases.items():
 for policy in ['2x','4x','8x']:
  ys={}
  for label,lib in libs.items():
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib)
   y,trace=s.render(args,x,48000,37,[0,0,0] if name!='maxfinite_internal' else [90,95,36],policy);ys[label]=y;raw[name+'_'+policy+'_'+label]=y
  rows.append({'name':name,'policy':policy,'frames':len(x),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'instrumented_vs_uninstrumented_unequal_words':int(np.count_nonzero(ys['instrumented'].view('u4')!=ys['candidate'].view('u4'))),'candidate_vs_std':s.score(ys['std'],ys['candidate'],48000),'output_peak':float(abs(ys['candidate']).max()),'recovery_nonzero':int(np.count_nonzero(ys['candidate'][4096:]))})
np.savez(P/'records.npz',**raw)
# Shared guard positive/negative native contract proves checkpoints actually reject nonfinite.
C=P/'contract.cpp';C.write_text('#include <dsp_lab/finite_diagnostic.hpp>\n#include <limits>\nint main(int argc,char**){float x=argc>1?std::numeric_limits<float>::infinity():0.f;dsp_lab::diagnostic::requireFinite(&x,1);}')
cc=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(SH/'src/dsp_lab/include'),str(C),'-o',str(P/'contract')];subprocess.run(cc,check=True,capture_output=True);subprocess.run([str(P/'contract')],check=True,capture_output=True);neg=subprocess.run([str(P/'contract'),'negative'],capture_output=True);assert neg.returncode!=0
patch=''
for q in [H,D]:patch+=''.join(difflib.unified_diff([],q.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+q.relative_to(SH).as_posix()))
(A/'dsp-lab.patch').write_text(patch)
result={'worker_id':'068','question':'Integrated nonlinear near-knee/subnormal/alternating support stress with internal finite checkpoints','kind':'experiment','status':'measured','method':'NativeAppleARM64 actualintegratedCMSISLUTSDKwrapper;11complete8192frame stereo numeric records×2/4/8,48kblock37; nofitting/trimming. Read-only diagnostic assertions before/afterclip/afterdecimation and capturedinputs/knees/gains, zerooutputchanges. UsesDSP Lab signals/provenance/metrics/rendertransport plusprivategenericfinitecheckpoint.','commands':[cmd,cc,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'scalar_results':{'records':len(rows),'std_screen_passes':sum(r['candidate_vs_std']['screen_pass'] for r in rows),'instrumentation_exact_cases':sum(r['instrumented_vs_uninstrumented_unequal_words']==0 for r in rows),'guard_negative_exit':neg.returncode,'internal_checkpoints_all_records_passed':True},'cases':rows,'hashes':{str(q):sha256(q) for q in [A/'run.py',H,D,p,P/'auto.dylib',P/'records.npz',*libs.values()]},'candidate_path':str(P/'auto.dylib'),'conclusion':'All observed internal signal/control boundaries remained finite, independently of final output sanitization; retain stdcurvecomparison and exactinstrumentation results.','limits':['NoCPU/hardware/listening/generalallFloatproof.','Near-knee .9 is declaredinput-domain boundary, corefilter/compressor/smoothing may move actualhighratecrossings; notexhaustiveactualkneeULPproof.','CMSISinternalpartialaccumulators/historynotinstrumented; onlysampleboundaries observed. Tiny samples mayflushunderexistinghostFPpolicy; noFPenvironmentchanged.','Fullsupportsamplephasecases finitecohortonly, noautomation/rate/state/handoverqualification.','PrivategenericAPIpackage/fullsuite/publishedpinnotqualified; instrumentationnotproductionproposal.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
