import sys,json,shutil,subprocess,difflib,importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/fatstack-r3-causal-compact');OUT=Path('/private/tmp/fatstack-r3-033');commands=[]
OUT.mkdir(exist_ok=True);shutil.copytree(BASE/'src',OUT/'src',dirs_exist_ok=True);shutil.copytree(BASE/'dsp-lab',OUT/'dsp-lab',dirs_exist_ok=True)
p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old
# Keep observations local to each capture; no state persists across reset/begin/callback.
s=s.replace('    void automatic(const double* left', '''    struct Observation {bool linear; int request;};
    Observation observeFrame(double left,double right,float kneeValue){
        const double peak=peakWindow.push(std::max(std::abs(left),std::abs(right)));
        const float knee=std::min(1.f,kneeWindow.push(kneeValue));
        const bool linear=peak*interpolationBound<double(knee)*.98;
        safeFrames=linear?safeFrames+1:0;
        return {linear,linear&&safeFrames>=std::uint64_t(sampleRate*.25)?ceiling+3:ceiling};
    }
    void applyObservation(Observation o){
        requested=o.request;
        if(!o.linear&&mode>=4){const bool highPathIsLive=remaining&&previous==ceiling;
            if(!highPathIsLive)warm(ceiling);
            mode=previous=ceiling;remaining=0;++switches;++safetyUpshifts;}
    }
    void automatic(const double* left''')
a=s.index('        const double peak=peakWindow.push',s.index('    void automatic('));b=s.index('\n    }\n#endif',a)
s=s[:a]+'''        (void)count;applyObservation(observeFrame(left[0],right[0],knees[0]));'''+s[b:]
s=s.replace('            int done=0;','''            int done=0;
#ifdef FATSTACK_ISLAND_AUTO
            bool pending=false;Observation next{};
#endif''')
a=s.index('                auto pw=peakWindow;');b=s.index('\n#else',a)
s=s[:a]+'''                std::array<Observation,64> observations;
                const int limit=std::min({64,count-done,remaining?remaining:64});
                int firstRequest=-1;
                for(int i=0;i<limit;++i){
                    const int j=done+i;
                    Observation o;
                    if(pending){o=next;pending=false;}
                    else o=observeFrame(left[j],right[j],knees[j]);
                    if(i==0)firstRequest=o.request;
                    if(o.request!=firstRequest){next=o;pending=true;break;}
                    observations[std::size_t(i)]=o;span=i+1;
                }'''+s[b:]
s=s.replace('active,post,span);','''active,post,span
#ifdef FATSTACK_ISLAND_AUTO
                    ,observations.data()
#endif
                );''')
s=s.replace('bool active,bool post,int count){\n        // Decide','''bool active,bool post,int count
#ifdef FATSTACK_ISLAND_AUTO
                 ,const Observation* observations=nullptr
#endif
                 ){
        // Decide''')
s=s.replace('else for(int n=0;n<count;++n)automatic(left+n,right+n,knees+n,1);','else for(int n=0;n<count;++n){if(observations)applyObservation(observations[n]);else automatic(left+n,right+n,knees+n,1);}')
p.write_text(s);(HERE/'planner.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
parent=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/causal-compact.json').read_text())
try:
 for c in parent['commands'][:4]:
  cmd=[v.replace(str(BASE),str(OUT))for v in c]
  if any(v.endswith('/sdk-test.cpp')for v in cmd):
   (OUT/'sdk-test.cpp').write_text((BASE/'sdk-test.cpp').read_text().replace(str(BASE),str(OUT)))
  commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 sdk=subprocess.run([str(OUT/'test')],check=True,capture_output=True,text=True)
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 def render(lib,x,c,block,factor='8x',events=False,variable=False):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-r3-034')if variable else Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,block,c,factor,events)[0]
 rows=[];inputs={}
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,c=recipe.workload(w,48000);inputs[w]=__import__('hashlib').sha256(x.tobytes()).hexdigest()
  for block,variable in [(37,False),(511,False),(128,True)]:
   for factor in ['1x','2x','4x','8x']:
    a=render(BASE/'adaptive.dylib',x,c,block,factor,True,variable);b=render(OUT/'adaptive.dylib',x,c,block,factor,True,variable)
    rows.append(dict(workload=w,block=block,variable=variable,factor=factor,unequal_words=int(np.count_nonzero(a.view('u4')!=b.view('u4')))))
 witnesses=np.load('/private/tmp/fatstack-r3-034/prefix-witnesses.npz');prefix=[]
 for block in [37,128,511]:
  for offset in [1,31,63]:
   tag=f'b{block}-o{offset}';a=render(OUT/'adaptive.dylib',witnesses[tag+'-input'],[30,20,-6],block);b=render(OUT/'adaptive.dylib',witnesses[tag+'-hotinput'],[30,20,-6],block);onset=(15000//block)*block+offset
   prefix.append(dict(block=block,offset=offset,word_exact_frozen=a.tobytes()==witnesses[tag+'-output'].tobytes()and b.tobytes()==witnesses[tag+'-hotoutput'].tobytes(),prefix_peak=float(np.max(abs(a-b)[:onset]))))
 result=dict(worker_id='033',question='Eliminate copied-window and duplicate scanning without changing causal span boundaries',kind='actual_plugin_single_observation_planner',status='limited_observation',method='Real monotonic windows advance once per input; local pending observation carries one boundary frame; span applies cached linear/request pair preserving warm-before-history and original grouping. No generic API added.',commands=commands,cases=rows,prefix=prefix,sdk=sdk.stdout,input_hashes=inputs,failures=[r for r in rows if r['unequal_words']]+[r for r in prefix if not r['word_exact_frozen'] or r['prefix_peak']],scalar_metrics={'records':len(rows),'unequal_words':sum(r['unequal_words']for r in rows),'prefix_pairs':len(prefix)},limitations=['No timing, hardware, listening or universal proof.','Inherited fidelity limitations remain.','Observed safeFrames is advanced during planning; only local apply uses cached observations; no callback/reset boundary pending state.'],artifact=str(HERE/'run.py'))
except Exception as e:
 result=dict(worker_id='033',status='failed',error=str(e),stderr=str(getattr(e,'stderr','')),commands=commands)
write_json(HERE/'result.json',result)
print(result.get('status'),result.get('scalar_metrics'),result.get('failures'))
