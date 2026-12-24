from pathlib import Path
import json,shutil,subprocess,hashlib,difflib,sys,importlib.util
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-049');O.mkdir(exist_ok=True)
commands=[];rows=[];patch=[]
header='''#pragma once
#include <cstdint>
#include <cstdio>
namespace r49 {inline std::uint64_t v[4096]{};inline void clear(){for(auto&x:v)x=0;}inline void dump(){for(int i=0;i<4096;++i)if(v[i])std::fprintf(stderr,"R49 %d %llu\\n",i,(unsigned long long)v[i]);}}
'''
for name,parent in [('sparse',Path('/private/tmp/fatstack-r3-044')),('guardband',Path('/private/tmp/fatstack-r3-guardband'))]:
 T=O/name;shutil.copytree(parent/'src',T/'src',dirs_exist_ok=True);shared=Path('/private/tmp/fatstack-r3-044/dsp-lab');shutil.copytree(shared,T/'dsp-lab',dirs_exist_ok=True);H=T/'dsp-lab/src/dsp_lab/include/dsp_lab';(H/'runtime_operation_counters.hpp').write_text(header)
 def edit(p,subs):
  old=p.read_text();s=old
  for a,b in subs:
   assert a in s,(str(p),a);s=s.replace(a,b)
  p.write_text(s);patch.append(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile=name+'/'+p.name,tofile=name+'/'+p.name)))
 edit(H/'runtime_cmsis_fir_f32.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('std::copy(other.state_.begin()', 'r49::v[1]+=state_.size()*4;std::copy(other.state_.begin()'),('void reset() noexcept {','void reset() noexcept {++r49::v[2];r49::v[3]+=state_.size()*4;'),('if(stride_==1)arm_fir_f32','++r49::v[100+count];r49::v[4]+=count*4;r49::v[5]+=(reversed_.size()-5)*4;if(stride_==1)arm_fir_f32')])
 edit(H/'runtime_fir_f32.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('for(std::size_t phase=0;phase<phases_.size();++phase) {','++r49::v[1000+count];r49::v[6]+=count*phases_.size();for(std::size_t phase=0;phase<phases_.size();++phase) {')])
 edit(H/'runtime_bounded_sparse_composition.hpp',[('for(size_t j=v.size()-1','r49::v[7]+=(v.size()-1)*4;for(size_t j=v.size()-1'),('float y=0;for(size_t j=0;j<a.size();','++r49::v[2000+a.size()];float y=0;for(size_t j=0;j<a.size();'),('std::copy(o.base_.begin()','r49::v[8]+=(base_.size()+history_.size())*4;std::copy(o.base_.begin()'),('void reset(){','void reset(){++r49::v[9];r49::v[10]+=(base_.size()+history_.size())*4;'),('else ++fallback;','else {++fallback;++r49::v[11];}'),('if(!admit)++omitted;','if(!admit){++omitted;++r49::v[12];}'),('++frames;return y;','++r49::v[13];++frames;return y;')])
 edit(H/'runtime_sparse_event_decimator.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('std::copy(o.pending_.begin()','r49::v[14]+=pending_.size()*4;std::copy(o.pending_.begin()'),('void reset(){','void reset(){++r49::v[15];r49::v[16]+=pending_.size()*4;'),('if(residual!=0){','++r49::v[17];if(residual!=0){++r49::v[18];'),('++macs_;','++macs_;++r49::v[19];')])
 edit(T/'src/LimiterIsland.h',[('void warm(int target) {','void warm(int target) {++r49::v[20];'),('path.render(history,first,int(cursor-first));','r49::v[21]+=cursor-first;path.render(history,first,int(cursor-first));'),('sharedFrames+=count;','r49::v[22]+=count;r49::v[23]+=count*4;sharedFrames+=count;'),('void reset(int initial){','void reset(int initial){++r49::v[24];')]+([('const auto unclipped=hi;','r49::v[25]+=sizeof(hi);const auto unclipped=hi;')] if name=='sparse' else []))
 p=T/'src/Fatstack.cpp';p.write_text(p.read_text()+'\nextern "C" void r49clear(){r49::clear();}\nextern "C" void r49dump(){r49::dump();}\n')
 data=json.load(open(R/'experiments/oversampling-fidelity-round3/agents/044/result.json'));cmd=next(c for c in data['commands'] if '-DFATSTACK_ISLAND_AUTO=1' in c and '-dynamiclib' in c);cmd=[v.replace('/private/tmp/fatstack-r3-044',str(T)) for v in cmd];commands.append(cmd);q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
host=(R/'experiments/adaptive-oversampling/host.cpp').read_text();host=host.replace('for(int cursor=0;cursor<frames;){','auto clear=(void(*)())dlsym(run.lib,"r49clear");auto dump=(void(*)())dlsym(run.lib,"r49dump");if(clear)clear();for(int cursor=0;cursor<frames;){');host=host.replace('cursor+=n;}','cursor+=n;if(cursor==n&&dump){std::cerr<<"COLD\\n";dump();clear();std::cerr<<"WARM\\n";}}',1);host=host.replace('for(float v:output)require','if(dump)dump();for(float v:output)require',1);(O/'host.cpp').write_text(host)
cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(O/'sparse/src'),'-I'+str(O/'sparse/dsp-lab/src/dsp_lab/include'),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(O/'host.cpp'),'-o',str(O/'host')];commands.append(cmd);q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
spec=importlib.util.spec_from_file_location('f',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']:
 x,controls=f.workload(w,48000)
 for name,parent in [('sparse',Path('/private/tmp/fatstack-r3-044')),('guardband',Path('/private/tmp/fatstack-r3-guardband'))]:
  outs=[]
  for lib in [parent/'adaptive.dylib',O/name/'adaptive.dylib']:
   cmd=[str(O/'host'),'render',str(lib),'48000','128',*[str(v) for v in controls],'3','1',str(len(x)),'1'];commands.append(cmd);p=subprocess.run(cmd,input=x.tobytes(),capture_output=True);assert p.returncode==0,p.stderr.decode();outs.append(p.stdout);(O/(name+'-'+w+'-'+('original' if len(outs)==1 else 'instrumented')+'.f32')).write_bytes(p.stdout)
   if lib.parent==O/name:(A/(name+'-'+w+'.counts.txt')).write_text(p.stderr.decode())
  rows.append(dict(candidate=name,workload=w,frames=len(x),input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),reference_sha256=hashlib.sha256(outs[0]).hexdigest(),instrumented_sha256=hashlib.sha256(outs[1]).hexdigest(),exact=outs[0]==outs[1]))
(A/'instrumentation.patch').write_text(''.join(patch));write_json(A/'result.json',dict(worker_id='049',question='Actual sparse044 versus guardband executed work shape',kind='value_preserving_instrumentation',status='complete',method='Cold first128 callback, warm remaining complete original records; events enabled; source operation counters, not timing/ISA.',commands=commands,hashes={str(p):sha256(p) for p in [Path(__file__),O/'host',*O.glob('*/adaptive.dylib'),*O.glob('*/src/LimiterIsland.h'),*O.glob('*/dsp-lab/src/dsp_lab/include/dsp_lab/runtime*counter*')]},scalar_metrics=rows,full_failures=[r for r in rows if not r['exact']],conclusion='See counts and README for attributable executed work; no CPU inference.',limitations=['CMSIS internal state-copy bytes are inferred from executed call count and numTaps, not instrumented vendor ISA.','Warm includes ongoing events, replay, transitions and tails; no independent postwarm reset cohort.','No CPU/device/production claim.'],artifacts={'runnable':str(Path(__file__))}))
print(rows)
subprocess.run([sys.executable,str(A/'finalize.py')],check=True)
