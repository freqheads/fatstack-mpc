"""Actual transparent linear-route falsification; no timing or production edits."""
import sys,json,shutil,subprocess,difflib,importlib.util,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
OUT=Path('/private/tmp/fatstack-r3-034');BASE=Path('/private/tmp/fatstack-r3-guardband')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
commands=[];rows=[];prefix=[];hashes={};witnesses={}
shutil.copytree('/private/tmp/fatstack-r3-vector-hermite/dsp-lab',OUT/'dsp-lab',dirs_exist_ok=True)
shutil.copy2(ROOT/'experiments/oversampling-fidelity-round3/agents/022/runtime_monotonic_window.hpp',OUT/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp')
shutil.copytree('/private/tmp/fatstack-r3-022/src',OUT/'src',dirs_exist_ok=True)
h=OUT/'src/LimiterIsland.h';old=h.read_text();s=old
start=s.index('        if(count>1){for(int n=0;n<count;++n)capture(')
end=s.index('        change();',start)
s=s[:start]+"""        if(count>1){
            int done=0;
            while(done<count){
                int span=1;
#ifdef FATSTACK_ISLAND_AUTO
                auto pw=peakWindow;auto kw=kneeWindow;
                auto safe=safeFrames;int firstRequest=-1;
                const int limit=std::min({64,count-done,remaining?remaining:64});
                for(int i=0;i<limit;++i){
                    const int j=done+i;
                    const double peak=pw.push(std::max(std::abs(left[j]),std::abs(right[j])));
                    const float knee=std::min(1.f,kw.push(knees[j]));
                    const bool linear=peak*interpolationBound<double(knee)*.98;
                    safe=linear?safe+1:0;
                    const int request=ceiling?(linear&&safe>=std::uint64_t(sampleRate*.25)?ceiling+3:ceiling):0;
                    if(i==0)firstRequest=request;
                    if(request!=firstRequest)break;
                    span=i+1;
                }
#else
                span=std::min(64,count-done);
#endif
                renderSpan(left+done,right+done,knees+done,legacyL+done,legacyR+done,gains+done,active,post,span);
                done+=span;
            }
            return;
        }
        renderSpan(left,right,knees,legacyL,legacyR,gains,active,post,count);
    }
    void renderSpan(const double* left,const double* right,const float* knees,
                 const float* legacyL,const float* legacyR,const double* gains,bool active,bool post,int count){
        // Decide every current/past frame; one unchanged-route span never crosses
        // hold eligibility, safety request or an existing fade completion.
#ifdef FATSTACK_ISLAND_AUTO
        for(int n=0;n<count;++n)automatic(left+n,right+n,knees+n,1);
#endif
"""+s[end:]
h.write_text(s)
(HERE/'transparent.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
parent=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text())
cmd=next(c for c in parent['commands']if str(BASE/'adaptive.dylib') in c);cmd=[v.replace(str(BASE),str(OUT)).replace('/private/tmp/fatstack-r3-vector-hermite/dsp-lab',str(OUT/'dsp-lab'))for v in cmd];commands.append(cmd);subprocess.run(cmd,check=True)
# Actual host receives alternating callback sizes; all other host semantics retained.
host=ROOT/'experiments/adaptive-oversampling/host.cpp';text=host.read_text();text=text.replace('int n=std::min(block,frames-cursor);if(events','int n=std::min(std::min(block,1+(cursor*17+36)%127),frames-cursor);if(events');(OUT/'host.cpp').write_text(text)
# Reuse host build flags from original study build helper.
import inspect
hostcmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(__import__('dsp_lab.cpp',fromlist=['get_include']).get_include()),'-I'+str(ROOT/'src'),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(OUT/'host.cpp'),'-o',str(OUT/'host')]
commands.append(hostcmd);subprocess.run(hostcmd,check=True)
def render(lib,x,c,block=128,variable=False,events=False,policy='8x'):
 return study.render(SimpleNamespace(output=OUT if variable else Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,block,c,policy,events)[0]
candidate=OUT/'adaptive.dylib';fixed=BASE/'fixed.dylib';records={}
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','fullband_quiet','hf_to_hot']:
 if name in ['fullband_quiet','hf_to_hot']:
  t=np.arange(30013)/48000;v=.05*np.sin(2*np.pi*21001*t);v[:1500]=0;v[-4000:]=0
  if name=='hf_to_hot':v[18011:20011]*=35
  x=np.column_stack([v,-.413*v]).astype('<f4');c=[30,20,-6]
 else:x,c=recipe.workload(name,48000)
 for variable,block in [(False,128),(False,37),(True,128)]:
  y=render(candidate,x,c,block,variable);f=render(fixed,x,c,block,variable);one=render(candidate,x,c,block,variable,policy='1x')
  rows.append(dict(case=name,block=block,variable_blocks=variable,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),vs_fixed8=study.score(f,y,48000),vs_1x=study.score(one,y,48000)))
  witnesses[f'case-{name}-{block}-{variable}-input']=x;witnesses[f'case-{name}-{block}-{variable}-output']=y;witnesses[f'case-{name}-{block}-{variable}-fixed8']=f;witnesses[f'case-{name}-{block}-{variable}-1x']=one
  if not variable and block==128:records[name]=y
# Future-onset pairs share the exact original input prefix. Check outputs before
# onset and before onset-32 separately; no fitting, trim or normalization.
for block in [37,128,511]:
 for offset in [1,31,63]:
  n=22013;t=np.arange(n)/48000;v=.07*np.sin(2*np.pi*21001*t);x=np.column_stack([v,-.413*v]).astype('<f4');onset=(15000//block)*block+offset
  z=x.copy();z[onset:onset+128]*=40;c=[30,20,-6]
  a=render(candidate,x,c,block);b=render(candidate,z,c,block);witnesses[f'b{block}-o{offset}-input']=x;witnesses[f'b{block}-o{offset}-hotinput']=z;witnesses[f'b{block}-o{offset}-output']=a;witnesses[f'b{block}-o{offset}-hotoutput']=b;d=np.max(np.abs(a-b),axis=1);ix=np.flatnonzero(d>0)
  prefix.append(dict(block=block,onset=onset,first_difference=int(ix[0])if len(ix)else None,leak_before_input_onset_peak=float(d[:onset].max()),leak_before_onset_minus32_peak=float(d[:onset-32].max()),leak_beyond32_frames=bool(np.any(d[:onset-32]>0))))
# Compare full untrimmed records and causal prefixes to actual022 oracle.
oracle=[];oracle_prefix=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,c=recipe.workload(name,48000)
 for variable,block in [(False,128),(False,37),(True,128)]:
  y=render(candidate,x,c,block,variable);o=render(Path('/private/tmp/fatstack-r3-022/adaptive.dylib'),x,c,block,variable)
  witnesses[f'oracle-{name}-{block}-{variable}']=o
  oracle.append(dict(case=name,block=block,variable_blocks=variable,metrics=study.score(o,y,48000),different_words=int(np.count_nonzero(o.view('u4')!=y.view('u4')))))
for block in [37,128,511]:
 for offset in [1,31,63]:
  key=f'b{block}-o{offset}';x=witnesses[key+'-input'];c=[30,20,-6]
  o=render(Path('/private/tmp/fatstack-r3-022/adaptive.dylib'),x,c,block);y=witnesses[key+'-output'];onset=(15000//block)*block+offset
  d=np.max(np.abs(o-y),axis=1);ix=np.flatnonzero(d>0)
  oracle_prefix.append(dict(block=block,offset=offset,first_batching_difference=int(ix[0])if len(ix)else None,batching_prefix_peak=float(d[:onset].max()),batching_full_peak=float(d.max())))
# Actual independent captured clipper projection, raw and declared96 pad.
refs=np.load('/private/tmp/fatstack-r2-084/actual-complete-records.npz');import ctypes
cap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');cap.postgain.restype=ctypes.c_float;post=cap.postgain();long=[]
for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 ref=(refs[w+'_long128']*np.float32(post)).astype(np.float32);y=records[w];x,c=recipe.workload(w,48000);one=render(candidate,x,c,policy='1x')
 a=study.score(np.pad(ref,((0,96),(0,0))),np.pad(y,((96,0),(0,0))),48000);b=study.score(np.pad(ref,((0,96),(0,0))),np.pad(one,((96,0),(0,0))),48000)
 long.append(dict(case=w,raw_vs_reference=study.score(ref,y,48000),analytical96_vs_reference=a,one_analytical96_vs_reference=b,rms_improvement_over1x_db=b['residual_rms_dbfs']-a['residual_rms_dbfs']))
with audio_workspace() as scratch:
 p=scratch/'prefix-witnesses.npz';np.savez(p,**witnesses);shutil.copy2(p,OUT/'prefix-witnesses.npz')
hashes={str(p):sha256(p)for p in [OUT/'prefix-witnesses.npz',h,candidate,BASE/'fixed.dylib',OUT/'host',OUT/'host.cpp',Path(__file__),Path('/private/tmp/fatstack-r2-084/actual-complete-records.npz')]}
hashes.update({str(p):sha256(p)for p in (OUT/'src').glob('*') if p.is_file()})
hashes.update({str(p):sha256(p)for p in (OUT/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')})
write_json(HERE/'result.json',dict(worker_id='034',question='Event-span batching of actual022 past-only decision timeline',kind='actual_event_span_batching_probe',status='rejected_prefix_causality'if any(p['leak_beyond32_frames']for p in prefix)else'limited_observation',method='NEW event-span batching capped64 and fade completion; decisions computed per-frame with copied monotonic windows and replayed into actual windows; private actual full-plugin guardband/Hermite build with 81-frame allocation-free maximum/minimum windows including only current and past frames; capture grouped by unchanged request. Float batching differences retained against022. Linear routes>=4 return native delayed32 value and skip FIR warm/render; nonlinear ceiling/history/hold unchanged. Complete asymmetric original startup/tails. Fixed37/128 and alternating1..127callbacks; future-onset adversaries at three block sizes.',commands=commands,hashes=hashes,scalar_metrics={'cases':len(rows),'prefix_cases':len(prefix),'leaks_beyond32':sum(p['leak_beyond32_frames']for p in prefix),'oracle_cases':len(oracle),'oracle_different_words':sum(r['different_words']for r in oracle),'maximum_batching_prefix_peak':max(r['batching_prefix_peak']for r in oracle_prefix)},cases=rows,oracle022=oracle,oracle_prefix=oracle_prefix,prefix_cases=prefix,long_reference=long,failures={'prefix_beyond32':[p for p in prefix if p['leak_beyond32_frames']],'oracle022':[r for r in oracle if r['different_words']],'batching_prefix':[r for r in oracle_prefix if r['batching_prefix_peak']>0],'fixed8_engineering_screen':[{'case':r['case'],'block':r['block'],'variable_blocks':r['variable_blocks'],'metrics':r['vs_fixed8']}for r in rows if not r['vs_fixed8']['screen_pass']]},raw_witnesses=str(OUT/'prefix-witnesses.npz'),execution_notes=['Initial correctness build command was killed by a 1-second tool timeout; subsequent complete run succeeded. Existing CMSIS object deployment-version warnings retained. No CPU timings taken.'],conclusion='Actual event-span probe; inspect prefix and oracle failures. No CPU, universal causality or production claim.',limitations=['No timing, hardware or listening evidence.','Independent reference is captured clipper projection, not upstream compressor alias oracle.','No universal causality proof or callback-invariance proof; legacy default source unmodified but no new legacy test. Per-frame decisions are preserved by construction; no instrumented internal state trace was added.','Existing022 generic monotonic window reused in private DSP Lab stage; no new reusable API, installed or production code changed. Controller span topology is plugin-specific.'],artifact=str(HERE/'run.py')))
print('complete',len(rows),'prefix failures',sum(p['leak_beyond32_frames']for p in prefix))
