from pathlib import Path
import shutil,json,subprocess,hashlib,difflib
from dsp_lab.provenance import sha256,write_json
P=Path(__file__).resolve().parent;R=P.parents[3];W=Path('/private/tmp/fatstack-r4-082');B=Path('/private/tmp/fatstack-r3-post-balanced')
W.mkdir(exist_ok=False);shutil.copytree(B/'src',W/'src');shutil.copytree(B/'dsp-lab',W/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__'))
h='''#pragma once
#include <array>
#include <cstdint>
namespace dsp_lab { namespace runtime {
template<unsigned N> struct AuditCounters { std::array<std::uint64_t,N> values{}; void add(unsigned i,std::uint64_t n=1) noexcept {values[i]+=n;} void reset() noexcept {values={};} };
}}
'''
doc='''# AuditCounters private proposal\n`AuditCounters<N>` owns N zero-initialized uint64 counters. `add(i,n=1) noexcept` adds an unsigned event count; precondition i<N, modulo unsigned overflow. `reset() noexcept` clears all values. No allocation, synchronization, audio arithmetic or latency. Single-thread ownership; caller names event indices and resets outside its observed interval. Example: `AuditCounters<2> c; c.add(0,64);`. Instrumented builds only; counters do not establish CPU cost.\n'''
hp=W/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_audit_counters.hpp';hp.write_text(h);(W/'dsp-lab/docs/AUDIT_COUNTERS.md').write_text(doc)
(P/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],h.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_audit_counters.hpp'))+''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/AUDIT_COUNTERS.md')))
patch=''
for name in ['LimiterIsland.h','FatstackCore.h']:
 p=W/'src'/name;o=p.read_text();s=o
 if name=='LimiterIsland.h':
  for old,new in [('void configure(int f) {','void configure(int f) { audit082.add(0);'),('Observation observeFrame(double left,double right,float kneeValue){','Observation observeFrame(double left,double right,float kneeValue){ audit082.add(1);'),('void automatic(const double* left,const double* right,const float* knees,int count) {','void automatic(const double* left,const double* right,const float* knees,int count) { audit082.add(2);'),('bool permitsLinear(const double* left,const double* right,const float* knees,int count){','bool permitsLinear(const double* left,const double* right,const float* knees,int count){ audit082.add(3);'),('if(ceiling==0){renderSpan','audit082.add(4);audit082.add(5,count);\n        if(ceiling==0 && !negative082){renderSpan'),('if(ceiling==0){requested=0;safeFrames=0;}','if(ceiling==0 && !negative082){requested=0;safeFrames=0;}'),('cursor+=std::uint64_t(count);','audit082.add(6,count);cursor+=std::uint64_t(count);')]:
   assert old in s,old;s=s.replace(old,new)
 else:
  s=s.replace('++colorFrames;','++colorFrames;audit082.add(7);')
  old='limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? std::copysign(1.0,a[ch][n]) :'
  assert old in s;s=s.replace(old,'limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? (audit082.add(8),std::copysign(1.0,a[ch][n])) :')
 p.write_text(s);patch+=''.join(difflib.unified_diff(o.splitlines(True),s.splitlines(True),fromfile='a/src/'+name,tofile='b/src/'+name))
(P/'instrumentation.patch').write_text(patch)
probe='''#include <dsp_lab/runtime_audit_counters.hpp>
#include <cstdio>
dsp_lab::runtime::AuditCounters<9> audit082;
#ifdef NEGATIVE082
constexpr bool negative082=true;
#else
constexpr bool negative082=false;
#endif
#include "src/Fatstack.cpp"
int main(){FatstackSkin p;p.prepare(48000,128);auto setup=audit082.values;audit082.reset();p.set(4,0);p.set(1,65);p.set(2,60);p.set(3,0);p.set(5,0);
float l[128],r[128],a[128],b[128];const float* in[]={l,r};float* out[]={a,b};mpc::ProcessContext c;c.inputs=in;c.outputs=out;c.numInputs=c.numOutputs=2;c.numFrames=128;
for(int block=0;block<16;++block){for(int i=0;i<128;++i){int n=block*128+i;l[i]=block<2?0.f:float(1.8*std::sin(n*.131));r[i]=block<2?0.f:float(.6*std::cos(n*.237));}if(block==8)p.set(2,20);p.process(c);}
std::printf("{\\"setup\\":[");for(int i=0;i<9;++i)std::printf("%s%llu",i?",":"",(unsigned long long)setup[i]);std::printf("],\\"process\\":[");for(int i=0;i<9;++i)std::printf("%s%llu",i?",":"",(unsigned long long)audit082.values[i]);std::printf("]}\\n");}
'''
(W/'probe.cpp').write_text(probe);(P/'probe.cpp').write_text(probe)
write_json(P/'PLAN.json',dict(objective='selected1 detector bypass separate from observer/proxy/control overhead; disabled capture/render ceiling guard negative',frames=2048,rate=48000,block=128,policies=['off','default'],sources={str(p.relative_to(W)):sha256(p) for p in [W/'src/LimiterIsland.h',W/'src/FatstackCore.h',W/'probe.cpp',hp]}))
base=json.load(open(R/'experiments/oversampling-efficiency-round4/agents/054/result.json'))['commands'][0];base=[v.replace('/private/tmp/fatstack-r4-054','/private/tmp/fatstack-r4-082') for v in base]
rows=[]
for policy in ['off','default']:
 for neg in [False,True]:
  cmd=base[:];cmd[-1]=str(W/(policy+('-negative' if neg else '-control')))
  if policy=='default':cmd.remove('-ffp-contract=off')
  if neg:cmd.insert(1,'-DNEGATIVE082')
  q=subprocess.run(cmd,capture_output=True,text=True);row=dict(policy=policy,negative=neg,compile_argv=cmd,exit=q.returncode,stderr=q.stderr)
  if q.returncode==0:
   q=subprocess.run([cmd[-1]],capture_output=True,text=True);row.update(run_exit=q.returncode,scalars=json.loads(q.stdout),binary_sha256=sha256(cmd[-1]))
  rows.append(row)
write_json(P/'runs.json',rows)
print(json.dumps(rows,indent=2))
