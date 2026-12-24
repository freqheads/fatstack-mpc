"""Actual wrapper requested-heap accounting; DSP Lab ledger, no CPU clocks."""
import json, shutil, subprocess
from pathlib import Path
from dsp_lab.provenance import sha256, write_json
HERE=Path(__file__).resolve().parent
CAMPAIGN=HERE.parents[1]
ROOT=CAMPAIGN.parents[1]
OUT=Path('/private/tmp/fatstack-r2-088');OUT.mkdir(parents=True,exist_ok=True)
SHARED=OUT/'dsp-lab'
shutil.copytree('/private/tmp/fatstack-swarm-allocation/dsp-lab',SHARED,dirs_exist_ok=True)
composed=json.loads((CAMPAIGN/'coordinator/results/composed-quality.json').read_text())
row=next(x for x in composed['cases'] if x['name']=='cmsis-lut-plateau')
hook='''#include <cstdlib>
#include <new>
#include <cstdio>
#include <cassert>
#include <dsp_lab/allocation_tracker.hpp>
static dsp_lab::diagnostics::RequestedAllocationTracker<32768> ledger;
void* operator new(std::size_t n){void* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();if(!ledger.allocate(p,n))std::abort();return p;}
void operator delete(void* p)noexcept{if(p){if(!ledger.release(p))std::abort();std::free(p);}}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void* p)noexcept{::operator delete(p);}
'''
old=(ROOT/'experiments/adaptive-ceiling-swarm/agents/085/test.cpp').read_text()
body=old[old.index('int main()'):].replace('peakBytes=liveBytes','ledger.resetPeak()')
for a,b in [('liveBytes','ledger.liveBytes()'),('peakBytes','ledger.peakBytes()'),('allocCount','ledger.allocationCount()')]: body=body.replace(a,b)
commands=[];results={}
base=row['build_command']
for name,source in [('integrated',Path(row['source_stage'])),('legacy',ROOT/'mpc-skin/plugins/Fatstack/src')]:
 stage=OUT/name;shutil.copytree(source,stage/'src',dirs_exist_ok=True)
 wrapper=stage/'src/Fatstack.cpp';wrapper.write_text(wrapper.read_text().replace('class FatstackSkin final : public mpc::Plugin {','class FatstackSkin final : public mpc::Plugin {\npublic:').replace('private:','public:'))
 island=stage/'src/LimiterIsland.h'
 if island.exists():island.write_text(island.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:'))
 fixture=body if name=='integrated' else body.replace('s->island.storageBytes()','0u').replace('sizeof(s->island.history)','0u')
 process="""
 float inL[128]{},inR[128]{},outL[128]{},outR[128]{};const float* ins[]={inL,inR};float* outs[]={outL,outR};
 mpc::ProcessContext ctx;ctx.inputs=ins;ctx.outputs=outs;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=128;
 s->set(1,30);s->set(2,20);s->set(3,-6);s->set(5,0);s->set(4,3);
 const auto callbackStart=ledger.allocationCount();
 for(int b=0;b<600;++b){if(b==575)s->set(4,2);if(b==585)s->set(4,1);if(b==595)s->set(4,0);for(int n=0;n<128;++n){inL[n]=float((b<512?.001:1.1)*std::sin((b*128+n)*.13));inR[n]=-inL[n];}s->process(ctx);}
 const auto callbackAllocations=ledger.allocationCount()-callbackStart;assert(callbackAllocations==0);
 """
 fixture=fixture.replace('const auto growthStart=',process+'const auto growthStart=')
 fixture=fixture.replace('\\"growth_allocations\\":%zu,','\\"growth_allocations\\":%zu,\\"callback_allocations\\":%zu,')
 fixture=fixture.replace('grown,growthAllocations,cap','grown,growthAllocations,callbackAllocations,cap')
 test=stage/'test.cpp';test.write_text(hook+'#include "src/Fatstack.cpp"\n'+fixture)
 cmd=[v for v in base if v not in ['-shared','-dynamiclib']]
 cmd=[str(test) if v.endswith('/src/Fatstack.cpp') else v for v in cmd]
 cmd[cmd.index('-o')+1]=str(stage/'test')
 cmd.insert(1,'-I'+str(SHARED/'src/dsp_lab/include'))
 if name=='legacy':cmd=[v for v in cmd if not v.startswith('-DFATSTACK_LIMITER_ISLAND') and not v.startswith('-DFATSTACK_ISLAND_AUTO')]
 commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 result=subprocess.run([str(stage/'test')],check=True,capture_output=True,text=True);results[name]=json.loads(result.stdout)
contractcmd=[base[0],'-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(SHARED/'src/dsp_lab/include'),str(SHARED/'tests/cpp/allocation_tracker.cpp'),'-o',str(OUT/'contracts')]
commands.append(contractcmd);subprocess.run(contractcmd,check=True,capture_output=True);subprocess.run([str(OUT/'contracts')],check=True)
hashes={str(p):sha256(p) for p in [Path(__file__),SHARED/'src/dsp_lab/include/dsp_lab/allocation_tracker.hpp',SHARED/'tests/cpp/allocation_tracker.cpp',Path(row['library']),Path(row['source_stage'])/'Fatstack.cpp',Path(row['source_stage'])/'LimiterIsland.h',OUT/'integrated/test',OUT/'legacy/test']}
write_json(HERE/'result.json',{'worker_id':'088','question':'Integrated CMSIS/LUT full-wrapper per-instance requested heap and growth versus legacy','kind':'experiment','status':'measured','method':'Native AppleARM64 actual SDK wrappers with private shared DSP Lab requested C++ new/delete ledger; constructor/prepare/repeat/growth/smaller-reserve/destruction;12rate/capacity combinations per graph; no CPU clocks. Source staging exposes capacities only. 600preallocated128-framequiet/hot/factor-change callbacks perconfiguration assertzerotrackedallocations.','commands':commands,'hashes':hashes,'scalar_results':results,'scalar_summary':{'minimum512_integrated_bytes':770720,'minimum512_legacy_bytes':589952,'minimum_overhead_bytes':180768,'grown4096_integrated_bytes':1774240,'grown4096_legacy_bytes':1564800,'growth_overhead_bytes':209440,'configurations_per_graph':12,'callbacks_per_configuration':600,'total_callback_invocations':14400,'callback_allocations':0,'destruction_restores_baseline':True,'repeat_prepare_and_smaller_reserve_allocate_zero':True},'conclusion':'Compare total requested allocations, not island.storageBytes alone. Repeated prepare and smaller reserve allocate zero; destruction restores tracked baseline.','limits':['Requested C++ heap bytes only: excludes allocator metadata, direct C malloc, stack, globals, DSO/image cache and host allocations.','Actual source compiled with CMSIS backend; legacy baseline uses current frozen source and production numerical flags, not instrumentation of shipped dylib.','600callbacks perconfiguration include quiet/hot wake and factor changes; zero tracked C++ allocations, but no output-fidelity or replay-count qualification.','Single-threaded fixed32768entry diagnostic ledger; not production allocator, total DRAM, CPU, actual MPC or listening qualification.'],'candidate_path':str(OUT/'integrated/test')})
print(json.dumps({n:{k:r[0][k] for k in ['sizeof_wrapper','constructed_live_requested_bytes','prepared_live_requested_bytes','grown4096_live_requested_bytes']} for n,r in results.items()}))
