import sys,json,shutil,subprocess,difflib,importlib.util,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/fatstack-r3-033');OUT=Path('/private/tmp/fatstack-r3-045');commands=[]
OUT.mkdir(exist_ok=True);shutil.copytree(BASE/'src',OUT/'src',dirs_exist_ok=True);shutil.copytree(BASE/'dsp-lab',OUT/'dsp-lab',dirs_exist_ok=True)
p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old
s=s.replace('    struct Observation {bool linear; int request;};','''    bool queuesDirty=false;
    std::uint64_t certifiedFrames=0,rebuilds=0;
    // Private plugin policy: a permit only; a failed bound never changes routes.
    void rebuildQueues(){
        if(!queuesDirty)return;
        peakWindow.reset();kneeWindow.reset();
        const auto first=cursor>80?cursor-80:std::uint64_t(0);
        for(auto t=first;t<cursor;++t){const auto& f=history[t&127];
            peakWindow.push(std::max(std::abs(f.input[0]),std::abs(f.input[1])));kneeWindow.push(f.knee);}
        queuesDirty=false;++rebuilds;
    }
    bool permitsLinear(const double* left,const double* right,const float* knees,int count){
        if(remaining||mode<4||mode!=ceiling+3||requested!=mode||
           safeFrames<std::uint64_t(sampleRate*.25)||safeFrames<81||cursor<80)return false;
        double peak=0;float knee=1;
        for(auto t=cursor-80;t<cursor;++t){const auto& f=history[t&127];
            if(!std::isfinite(f.input[0])||!std::isfinite(f.input[1])||!std::isfinite(f.knee))return false;
            peak=std::max(peak,std::max(std::abs(f.input[0]),std::abs(f.input[1])));knee=std::min(knee,f.knee);}
        for(int i=0;i<count;++i){
            if(!std::isfinite(left[i])||!std::isfinite(right[i])||!std::isfinite(knees[i]))return false;
            peak=std::max(peak,std::max(std::abs(left[i]),std::abs(right[i])));knee=std::min(knee,knees[i]);}
        return peak*interpolationBound<double(knee)*.98;
    }
    struct Observation {bool linear; int request;};''')
s=s.replace('        const double peak=peakWindow.push','        rebuildQueues();\n        const double peak=peakWindow.push')
s=s.replace('remaining=writeOffset=0;safeFrames=', '''remaining=writeOffset=0;
#ifdef FATSTACK_ISLAND_AUTO
        queuesDirty=false;certifiedFrames=rebuilds=0;
#endif
        safeFrames=''')
s=s.replace('if(next!=ceiling){ceiling=requested=next;', '''if(next!=ceiling){
#ifdef FATSTACK_ISLAND_AUTO
        rebuildQueues();
#endif
        ceiling=requested=next;''')
s=s.replace('    void rateChanged(double rate){sampleRate=rate;safeFrames=0;}', '''    void rateChanged(double rate){
#ifdef FATSTACK_ISLAND_AUTO
        rebuildQueues();
#endif
        sampleRate=rate;safeFrames=0;}''')
s=s.replace('                std::array<Observation,64> observations;', '''                const int fastSpan=std::min(64,count-done);
                if(!pending&&permitsLinear(left+done,right+done,knees+done,fastSpan)){
                    safeFrames+=std::uint64_t(fastSpan);certifiedFrames+=std::uint64_t(fastSpan);queuesDirty=true;
                    renderSpan(left+done,right+done,knees+done,legacyL+done,legacyR+done,gains+done,active,post,fastSpan,nullptr,true);
                    done+=fastSpan;continue;
                }
                std::array<Observation,64> observations;''')
s=s.replace(',const Observation* observations=nullptr',',const Observation* observations=nullptr,bool certifiedLinear=false')
s=s.replace('else for(int n=0;n<count;++n){if(observations)', 'else if(!certifiedLinear)for(int n=0;n<count;++n){if(observations)')
p.write_text(s);(HERE/'stay-linear.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
parent=json.loads((ROOT/'experiments/oversampling-fidelity-round3/agents/033/result.json').read_text())
for c in parent['commands'][:4]:
 cmd=[v.replace(str(BASE),str(OUT))for v in c]
 if any(v.endswith('/sdk-test.cpp')for v in cmd):(OUT/'sdk-test.cpp').write_text((BASE/'sdk-test.cpp').read_text().replace(str(BASE),str(OUT)))
 commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sdk=subprocess.check_output([str(OUT/'test')],text=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
def render(lib,x,c,block,factor='8x',variable=False):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-r3-034')if variable else Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,block,c,factor,True)[0]
rows=[];inputs={}
for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,c=recipe.workload(w,48000);inputs[w]=hashlib.sha256(x.tobytes()).hexdigest()
 for block,variable in [(37,False),(511,False),(128,True)]:
  for factor in ['1x','2x','4x','8x']:
   a=render(BASE/'adaptive.dylib',x,c,block,factor,variable);b=render(OUT/'adaptive.dylib',x,c,block,factor,variable)
   rows.append(dict(workload=w,block=block,variable=variable,factor=factor,unequal_words=int(np.count_nonzero(a.view('u4')!=b.view('u4')))))
witnesses=np.load('/private/tmp/fatstack-r3-034/prefix-witnesses.npz');prefix=[]
for block in [37,128,511]:
 for offset in [1,31,63]:
  tag=f'b{block}-o{offset}'
  # Frozen witnesses used no events.
  def frozen(x):return study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'adaptive.dylib'),x,48000,block,[30,20,-6],'8x',False)[0]
  a=frozen(witnesses[tag+'-input']);b=frozen(witnesses[tag+'-hotinput']);onset=(15000//block)*block+offset
  prefix.append(dict(block=block,offset=offset,word_exact_frozen=a.tobytes()==witnesses[tag+'-output'].tobytes()and b.tobytes()==witnesses[tag+'-hotoutput'].tobytes(),prefix_peak=float(np.max(abs(a-b)[:onset]))))
# Independent 023 scalar oracle, extended to hazards on span boundaries and late resets/rate/ceiling.
probe=(ROOT/'experiments/oversampling-fidelity-round3/agents/023/probe.cpp').read_text()
probe=probe.replace('if(scenario==0)L[hold+517]=2.;','''if(scenario==0)L[hold+517]=2.;
 if(scenario>=5&&scenario<=7){int at=hold+512+(scenario==5?0:scenario==6?63:64);L[at]=2.;K[at+81]=.001f;}
''').replace('int resetAt=scenario==2?hold-1:-1,rateAt=scenario==3?hold-1:-1,ceilingAt=scenario==4?hold-1:-1;','int resetAt=scenario==2?hold-1:scenario==8?hold+700:-1,rateAt=scenario==3?hold-1:scenario==9?hold+700:-1,ceilingAt=scenario==4?hold-1:scenario==10?hold+700:-1;')
probe=probe.replace('island.reset(0);double ll', 'auto fast=island.certifiedFrames;auto rebuilds=island.rebuilds;island.reset(0);double ll')
probe=probe.replace('std::printf("{', 'std::printf("{\\\"fast_frames\\\":%llu,\\\"rebuilds\\\":%llu,').replace('rate,scenario,block,c,N,mismatches','(unsigned long long)fast,(unsigned long long)rebuilds,rate,scenario,block,c,N,mismatches')
(HERE/'probe.cpp').write_text(probe)
stage=OUT/'oracle';stage.mkdir(exist_ok=True)
t=p.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:').replace('for(int n=0;n<count;++n){const double fade=','for(int n=0;n<count;++n){trace(requested,mode,remaining);const double fade=')
(stage/'Instrumented.h').write_text(t)
original=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text())
base=next(c for c in original['commands']if '/private/tmp/fatstack-r3-guardband/adaptive.dylib'in c)
cmd=[v for v in base if not v.endswith('Fatstack.cpp')and v not in ['-shared','-dynamiclib']];cmd[1]='-I'+str(OUT/'dsp-lab/src/dsp_lab/include');cmd=cmd[:-2]+['-I'+str(stage),'-I'+str(OUT/'src'),str(HERE/'probe.cpp'),'-o',str(stage/'probe')]
commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
oracle=[]
for rate in [8000,44100,48000,96000,192000]:
 for scenario in range(11):
  for block in [1,37,0]:oracle.append(json.loads(subprocess.check_output([str(stage/'probe'),str(block),str(scenario),str(rate),'3'])))
fail=[r for r in rows if r['unequal_words']]+[r for r in prefix if not r['word_exact_frozen']or r['prefix_peak']]+[r for r in oracle if r['mismatches']or r['latency_bad']]
hashes={str(v):sha256(v)for v in list((OUT/'src').glob('*.h'))+list((OUT/'dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp'))+[OUT/'adaptive.dylib',stage/'probe',HERE/'run.py',HERE/'probe.cpp',Path('/private/tmp/fatstack-r3-034/prefix-witnesses.npz')]}
result=dict(worker_id='045',question='Permit-only stay-linear batching with exact lazy queue rebuild',kind='actual_private_plugin_optimization',status='completed_with_failures'if fail else'completed_limited',method='Parent033. Only settled native route with no pending observation, no fade, completed hold, >=81safe frames can certify <=64frames using peak/minK over past80 and current span; certificate failure only falls back to original causal033. Dirty queues rebuilt from actual past80 before current push, ceiling change or rate change. Plugin-local policy; existing DSP Lab kernels/window reused, no generic API added.',commands=commands,hashes=hashes,input_hashes=inputs,cases=rows,prefix=prefix,oracle=oracle,sdk=sdk,scalar_metrics={'records':len(rows),'unequal_words':sum(r['unequal_words']for r in rows),'prefix_pairs':len(prefix),'oracle_cases':len(oracle),'oracle_frame_mismatches':sum(r['mismatches']for r in oracle),'oracle_certified_frames':sum(r['fast_frames']for r in oracle),'oracle_rebuilds':sum(r['rebuilds']for r in oracle)},failures=fail,limitations=['No CPU timing/speed claim, hardware, listening, quality-over1x or universal numerical proof.','Existing filter/fidelity limitations unchanged.','Scalar probes trace actual isolated island; full48 plugin records cover inherited controls but not every possible event.','No shared infrastructure added.'],artifact=str(HERE/'run.py'))
write_json(HERE/'result.json',result);print(result['status'],result['scalar_metrics'],len(fail))
