from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;ROOT=A.parents[3];O=Path('/private/tmp/fatstack-r2-050');O.mkdir(exist_ok=True)
base=Path('/private/tmp/fatstack-r2-043');shutil.copytree(base/'src',O/'src',dirs_exist_ok=True)
p=O/'src/Fatstack.cpp';old=p.read_text();s=old
s=s.replace('bool adaptiveGraph=true, pendingAdaptive=true;','''bool adaptiveGraph=true, pendingAdaptive=true;
    bool adaptivePrepared=false, legacyPrepared=false;
    void prepareGraph(bool adaptive) {
        if(adaptive && !adaptivePrepared) {
            commonCore.prepare(sampleRate,capacity);
            commonCore.setLimiterObserver(&FatstackLimiterIsland::observe,&island);
            island.prepare(capacity,sampleRate);adaptivePrepared=true;
        } else if(!adaptive && !legacyPrepared) {
            for(size_t i=0;i<engines.size();++i)engines[i].prepare(sampleRate,capacity,1<<i);
            legacyPrepared=true;
        }
    }''')
s=s.replace('pendingAdaptive=next;return true;','if(lifecyclePrepared())prepareGraph(next);pendingAdaptive=next;return true;')
s=s.replace('if(adaptiveGraph) {\n        commonCore.publicRateNotify','if(adaptivePrepared) {\n        commonCore.publicRateNotify')
s=s.replace('for (auto& engine : engines) engine.publicRateNotify(sampleRate);','if(legacyPrepared)for (auto& engine : engines) engine.publicRateNotify(sampleRate);')
s=s.replace('if(adaptiveGraph) {\n        island.reserve','if(adaptivePrepared) {\n        island.reserve')
s=s.replace('for (auto& engine : engines) engine.resizeScratch(requested);','if(legacyPrepared)for (auto& engine : engines) engine.resizeScratch(requested);')
block='''{
        commonCore.prepare(sampleRate,capacity);
        commonCore.setLimiterObserver(&FatstackLimiterIsland::observe,&island);
        island.prepare(capacity,sampleRate);
}
{
        for (size_t i = 0; i < engines.size(); ++i) engines[i].prepare(sampleRate, capacity, 1 << i);
}'''
assert block in s;s=s.replace(block,'prepareGraph(pendingAdaptive);')
p.write_text(s);(A/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/Fatstack.cpp',tofile='b/Fatstack.cpp')))
r=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text());cmd=r['commands'][0].copy();cmd=[str(O/'src/Fatstack.cpp') if v==str(base/'src/Fatstack.cpp') else v for v in cmd];cmd[cmd.index('-o')+1]=str(O/'auto.dylib');subprocess.run(cmd,check=True,capture_output=True)
# Actual SDK chunk/schema/legacy automation fixture, unchanged assertions.
test=(ROOT/'experiments/oversampling-near1x-round2/agents/079/test.cpp').read_text().replace('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib',str(O/'auto.dylib')).replace('/private/tmp/fatstack-r2-079/input.bin',str(O/'input.bin'))
(A/'test.cpp').write_text(test);sdkcmd=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/079/commands.json').read_text());sdkcmd=[str(A/'test.cpp') if v.endswith('/079/test.cpp') else v for v in sdkcmd];sdkcmd[sdkcmd.index('-o')+1]=str(O/'sdk-test');subprocess.run(sdkcmd,check=True,capture_output=True);sdk=json.loads(subprocess.check_output([str(O/'sdk-test')],text=True))
# Measure requested heap using maintained private DSP Lab ledger, not clocks.
ledger=Path('/private/tmp/fatstack-swarm-allocation/dsp-lab/src/dsp_lab/include')
hook=(ROOT/'experiments/oversampling-near1x-round2/agents/088/run.py').read_text().split("hook='''",1)[1].split("'''",1)[0]
fixture=r'''
int main(){
 auto start=ledger.liveBytes();auto*s=new FatstackSkin;s->prepare(48000,128);auto adaptive=ledger.liveBytes()-start;
 auto before=ledger.allocationCount();float il[128]{},ir[128]{},ol[128]{},orr[128]{};const float*in[]={il,ir};float*out[]={ol,orr};mpc::ProcessContext c;c.inputs=in;c.outputs=out;c.numInputs=c.numOutputs=2;c.numFrames=128;for(int b=0;b<1000;++b)s->process(c);assert(ledger.allocationCount()==before);
 s->prepareGraph(false);auto both=ledger.liveBytes()-start;s->pendingAdaptive=false;s->reset();before=ledger.allocationCount();for(int b=0;b<1000;++b)s->process(c);assert(ledger.allocationCount()==before);delete s;assert(ledger.liveBytes()==start);
 s=new FatstackSkin;s->pendingAdaptive=false;s->prepare(48000,128);auto legacy=ledger.liveBytes()-start;before=ledger.allocationCount();for(int b=0;b<1000;++b)s->process(c);assert(ledger.allocationCount()==before);s->prepareGraph(true);s->pendingAdaptive=true;s->reset();before=ledger.allocationCount();for(int b=0;b<1000;++b)s->process(c);assert(ledger.allocationCount()==before);delete s;assert(ledger.liveBytes()==start);
 printf("{\"adaptive_only_bytes\":%zu,\"legacy_only_bytes\":%zu,\"both_bytes\":%zu,\"zero_allocation_callbacks\":4000}",adaptive,legacy,both);
}
'''
# Access changes only in diagnostic stage, candidate dylib above remains normal.
p.write_text(s.replace('class FatstackSkin final : public mpc::Plugin {','class FatstackSkin final : public mpc::Plugin {\npublic:').replace('private:','public:'))
(O/'heap.cpp').write_text(hook+'\n#include "src/Fatstack.cpp"\n'+fixture)
heapcmd=[v for v in cmd if v not in ['-shared','-dynamiclib']];heapcmd=[str(O/'heap.cpp') if v==str(p) else v for v in heapcmd];heapcmd.insert(1,'-I'+str(ledger));heapcmd[heapcmd.index('-o')+1]=str(O/'heap');subprocess.run(heapcmd,check=True,capture_output=True);heap=json.loads(subprocess.check_output([str(O/'heap')],text=True));p.write_text(s)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(workload,48000)
 for factor in ('1x','2x','4x','8x'):
  a,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=O/'auto.dylib'),x,48000,37,controls,factor)
  b,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=base/'auto.dylib'),x,48000,37,controls,factor)
  rows.append({'workload':workload,'factor':factor,'input_hash':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':study.score(b,a,48000)})
write_json(A/'result.json',{'worker_id':'050','question':'Lineage-lazy SDK graph preparation outside processing','kind':'experiment','status':'implemented_and_tested','method':'One private native AppleARM64 full SDK wrapper043 with prepare-on-first-lineage. Actual chunk dispatcher ensures new graph before SDK mutates/reset; initial callback prepare creates selected lineage only. Previously prepared graphs remain resident, grow and receive rate updates. No clocks.','commands':[cmd,sdkcmd,heapcmd],'scalar_results':{'records':len(rows),'word_exact':sum(q['metrics']['unequal_float_words']==0 for q in rows),'heap':heap,'sdk':sdk,'fresh_adaptive_saved_bytes_vs_both':heap['both_bytes']-heap['adaptive_only_bytes'],'fresh_legacy_saved_bytes_vs_both':heap['both_bytes']-heap['legacy_only_bytes']},'cases':rows,'hashes':{'candidate':sha256(O/'auto.dylib'),'source':sha256(p),'recipe':sha256(Path(__file__)),'heap_test':sha256(O/'heap.cpp'),'test':sha256(A/'test.cpp'),'legacy_input':sha256(O/'input.bin')},'candidate_path':str(O/'auto.dylib'),'conclusion':'Lazy first-lineage preparation reduces single-lineage requested heap; once both lineages have loaded both remain resident. Tested processing does not allocate and original complete records are exact.','limits':['Native only; no MPC/ARM execution, CPU or listening claim.','First graph prepare can occur on SDK first callback exactly as original host lifecycle; new lineage allocation occurs in effSetChunk dispatcher, assumed host state/control thread, no universal host-thread guarantee.','No unloading of dormant graph after switching, no total DRAM claim.','4000 direct wrapper callbacks cover silent records; actual SDK17920-word legacy automation and16fulloriginal adaptive records are separate coverage.','No new generic mechanism: existing private DSP Lab allocation ledger, metrics, provenance and existing compiler recipes reused unchanged.','Memory measured requested C++ allocations only; excludes direct malloc, allocator overhead, stack and globals.']})
print(json.dumps({'sdk':sdk,'heap':heap,'exact':sum(q['metrics']['unequal_float_words']==0 for q in rows)}))
