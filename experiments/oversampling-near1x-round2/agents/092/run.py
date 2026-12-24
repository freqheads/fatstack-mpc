from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
ROOT=Path(__file__).resolve().parents[4]; HERE=Path(__file__).resolve().parent; OUT=Path('/private/tmp/fatstack-r2-092'); INC=OUT/'dsp-lab/src/dsp_lab/include'; (INC/'dsp_lab').mkdir(parents=True,exist_ok=True)
header='''#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace dsp_lab { namespace instrumentation {
template<std::size_t N,bool Enabled> struct WorkLedger {
 void add(std::size_t,std::uint64_t) noexcept {} void reset() noexcept {}
 void copy(std::uint64_t* p) const noexcept {for(std::size_t i=0;i<N;++i)p[i]=0;}
};
template<std::size_t N> struct WorkLedger<N,true> {
 std::array<std::uint64_t,N> counts{};
 void add(std::size_t i,std::uint64_t n) noexcept {counts[i]+=n;}
 void reset() noexcept {counts={};}
 void copy(std::uint64_t* p) const noexcept {for(std::size_t i=0;i<N;++i)p[i]=counts[i];}
};
}}
'''; (INC/'dsp_lab/work_ledger.hpp').write_text(header)
fields=['render_base_channel_frames','upsampled_channel_samples','clip_channel_samples','decimator_input_channel_samples','fused_channel_frames','prime_logical_channel_frames','prime_upsampled_channel_samples','prime_clip_channel_samples','prime_down_history_channel_samples','detector_history_frames','detector_current_frames','history_frame_writes','dual_old_branch_base_frames','blend_frames','knee_comparison_frames','knee_interpolated_samples']
basecmd=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/065/result.json').read_text())['commands'][1]
commands=[];sources={};libs={}
for name,base in [('direct065',Path('/private/tmp/fatstack-r2-065/simd043')),('simd043',Path('/private/tmp/fatstack-r2-043')),('bounded',Path('/private/tmp/fatstack-r2-bounded-proxy'))]:
 dest=OUT/name;shutil.copytree(base/'src',dest/'src',dirs_exist_ok=True); p=dest/'src/LimiterIsland.h';old=p.read_text();s=old.replace('#include <array>','#include <dsp_lab/work_ledger.hpp>\n#ifndef FATSTACK_WORK_COUNTERS\n#define FATSTACK_WORK_COUNTERS 0\n#endif\n#include <array>');s=s.replace('    struct Path {','    using Ledger=dsp_lab::instrumentation::WorkLedger<16,FATSTACK_WORK_COUNTERS!=0>;\n    Ledger work;\n    struct Path {\n        Ledger* work=nullptr;')
 s=s.replace('        void render(const','        void render(const')
 s=s.replace('            // Both channels', '            // Both channels')
 s=s.replace('if(history[(start+std::uint64_t(n)-16)&127].knee!=firstKnee)', 'if((work->add(14,1),history[(start+std::uint64_t(n)-16)&127].knee!=firstKnee))')
 s=s.replace('phaseKnees[n*factor+phase]=', 'work->add(15,1),phaseKnees[n*factor+phase]=')
 s=s.replace('if(linearOnly){fused[c].process', 'work->add(0,count);\n                if(linearOnly){work->add(4,count);fused[c].process')
 s=s.replace('                up[c].process(in.data(),hi.data(),std::size_t(count));', '                work->add(1,count*factor);work->add(2,count*factor);work->add(3,count*factor);\n                up[c].process(in.data(),hi.data(),std::size_t(count));')
 if 'void prime(' in s:
  s=s.replace('if(linearOnly){fused[c].primeHistory', 'work->add(5,count);\n                if(linearOnly){fused[c].primeHistory')
  s=s.replace('const int skip=std::max(0,count-32);', 'work->add(6,std::min(count,32)*factor);work->add(7,std::min(count,32)*factor);work->add(8,std::min(count,32)*factor);\n                const int skip=std::max(0,count-32);')
 s=s.replace('const auto& f=history[(cursor-back)&127];','work.add(9,1);const auto& f=history[(cursor-back)&127];')
 s=s.replace('for(int n=0;n<count;++n){peak=', 'for(int n=0;n<count;++n){work.add(10,1);peak=')
 s=s.replace('paths[std::size_t(i)].linearOnly=', 'paths[std::size_t(i)].work=&work;paths[std::size_t(i)].linearOnly=')
 s=s.replace('void reset(int initial){history={};', 'void reset(int initial){work.reset();history={};')
 s=s.replace('    std::size_t storageBytes()const', '    void workCounters(std::uint64_t* values)const{work.copy(values);}\n    std::size_t storageBytes()const')
 s=s.replace('for(int n=0;n<count;++n){auto& f=', 'work.add(11,count);\n        for(int n=0;n<count;++n){auto& f=')
 s=s.replace('if(remaining&&previous&&previous!=mode)paths[std::size_t(previous-1)].render(history,cursor,count);','if(remaining&&previous&&previous!=mode){work.add(12,count);paths[std::size_t(previous-1)].render(history,cursor,count);}')
 s=s.replace('for(int n=0;n<count;++n){const double fade=', 'for(int n=0;n<count;++n){if(remaining)work.add(13,1);const double fade=')
 p.write_text(s);(HERE/(name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
 cpp=dest/'src/Fatstack.cpp';c=cpp.read_text().replace('    void copyIslandCounters(', '    void workCounters(std::uint64_t* values)const{island.workCounters(values);}\n    void copyIslandCounters(');c+='\nextern "C" __attribute__((visibility("default"))) void FatstackWorkCounters(AEffect* e,std::uint64_t* v){if(e&&v)static_cast<FatstackSkin*>(mpc::detail::self(e))->workCounters(v);}\n';cpp.write_text(c)
 cmd=[v.replace('/private/tmp/fatstack-r2-065/simd043/',str(dest)+'/') for v in basecmd];cmd[1:1]=['-I'+str(INC),'-DFATSTACK_WORK_COUNTERS=1'];cmd[1:1]=(['-I/private/tmp/fatstack-r2-041/dsp-lab/src/dsp_lab/include'] if name=='bounded' else []);commands.append(cmd);subprocess.run(cmd,check=True);libs[name]=dest/'auto.dylib';sources[name]=sha256(p)
host=(Path('/private/tmp/fatstack-r2-065/host.cpp')).read_text();needle=' void info(std::ostream& s)const{';host=host.replace(needle,needle+'''std::uint64_t v[16]={}; auto f=reinterpret_cast<void(*)(AEffect*,std::uint64_t*)>(dlsym(lib,"FatstackWorkCounters"));if(f)f(e,v); s<<"\\"work\\":[";for(int i=0;i<16;++i){if(i)s<<',';s<<v[i];}s<<"],";std::uint64_t old[9]={};old[7]=1234567;old[8]=7654321;auto g=reinterpret_cast<void(*)(AEffect*,std::uint64_t*)>(dlsym(lib,"FatstackIslandCounters"));g(e,old);require(old[7]==1234567&&old[8]==7654321,"seven word ABI overrun");s<<"\\"legacy7\\":[";for(int i=0;i<7;++i){if(i)s<<',';s<<old[i];}s<<"],";''');(OUT/'host.cpp').write_text(host)
cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include',str(OUT/'host.cpp'),'-o',str(OUT/'host')];commands.append(cmd);subprocess.run(cmd,check=True)
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ['quiet_bass','quiet_to_hot','busy_transients']:
 x,controls=recipe.workload(workload,48000)
 for name,lib in libs.items():
  trace=OUT/(name+'-'+workload+'.json');cmd=[str(OUT/'host'),'render',str(lib),'48000','128',*[str(v) for v in controls],'3','0',str(len(x)),'1',str(trace)];commands.append(cmd);y=render_float32(cmd,x);t=json.loads(trace.read_text());rows.append(dict(candidate=name,workload=workload,frames=len(x),input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),output_sha256=__import__('hashlib').sha256(y.tobytes()).hexdigest(),work=dict(zip(fields,t['work'])),legacy7=t['legacy7']))
write_json(HERE/'result.json',dict(worker_id='092',question='Actual physical highrate detector replay and fade attribution',kind='experiment',status='measured',method='Private compile-time optional shared16word ledger at actual island loop/call boundaries; native AppleARM64 actual SDK fullwrapper cold complete synthetic records, no clocks. Separate export preserves seven-word legacy ABI guarded by two canaries.',commands=commands,source_hashes=sources,binary_hashes={k:sha256(v) for k,v in libs.items()},fields=fields,cases=rows,scalar_results={'cases':len(rows),'legacy_abi_canaries_passed':len(rows)},conclusion='Actual work separates direct065 partial nonlinear priming from logical64 replay and linear state-only priming; counts all render calls including old fade paths.',limits=['Not CPU timing or MPC/hardware evidence; physical sample counts are not operations or speed.','Bounded proxy cached detector traversal needs separate cache internal attribution; loop counters capture executed frame visits only.','Counterdisabled default API implemented but compiled-out exact audio qualification belongs separate worker087.','Finite native corpus; counters uint64 wrap unchecked; not concurrent or realtime host-read safe.'],candidate_paths={k:str(v) for k,v in libs.items()}))
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/work_ledger.hpp')))
print(json.dumps({'cases':len(rows),'direct':rows[0]}))
