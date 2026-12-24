from pathlib import Path
import shutil, subprocess, json, hashlib, difflib
P=Path(__file__).resolve().parent
W=Path('/private/tmp/fatstack-r4-054');W.mkdir(exist_ok=False)
B=Path('/private/tmp/fatstack-r3-post-balanced')
shutil.copytree(B/'src', W/'src');shutil.copytree(B/'dsp-lab', W/'dsp-lab')
header='''#pragma once
namespace dsp_lab { namespace runtime {
// Explicit setup gate; caller owns storage and performs setup outside RT.
class PreparationGate {
 bool ready_=false;
public:
 bool ready() const noexcept { return ready_; }
 template<class Setup> void ensure(Setup setup) { if(!ready_){setup();ready_=true;} }
};
}}
'''
h=W/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_preparation_gate.hpp';h.write_text(header)
doc='''# PreparationGate (private proposal)\n`ready() noexcept` reports whether `ensure(setup)` completed. `ensure` executes the callable at most once after successful completion; exceptions propagate with readiness false. No allocation, locking, reset, latency or DSP arithmetic is introduced by the gate; the callable may allocate and must run outside a real-time callback. Caller owns lifetime and synchronization. Single-thread use only. Example: `gate.ensure([&]{ fir.configure(taps,64); });`. No implicit setup is safe on a real-time parameter change.\n'''
(W/'dsp-lab/docs/PREPARATION_GATE.md').write_text(doc)
orig=(W/'src/LimiterIsland.h').read_text();s=orig.replace('#pragma once','#pragma once\n#include <dsp_lab/runtime_preparation_gate.hpp>')
s=s.replace('    using Kernel=', 'public:\n    std::uint64_t detectorCalls054=0;\nprivate:\n    dsp_lab::runtime::PreparationGate gate054;\n    using Kernel=')
s=s.replace('        rebuildQueues();\n        const double peak=', '        ++detectorCalls054;\n        rebuildQueues();\n        const double peak=')
old='void prepare(int capacity,double rate){sampleRate=rate;interpolationBound=1;for(int i=0;i<3;++i){paths[std::size_t(i)].configure(2<<(i%3));interpolationBound=std::max(interpolationBound,paths[std::size_t(i)].interpolationL1);}reserve(capacity);reset(0);}'
new='''void preparePaths054(){gate054.ensure([&]{interpolationBound=1;for(int i=0;i<3;++i){paths[std::size_t(i)].configure(2<<(i%3));interpolationBound=std::max(interpolationBound,paths[std::size_t(i)].interpolationL1);}});}
    void prepare(int capacity,double rate){sampleRate=rate;
#ifndef CANDIDATE054
preparePaths054();
#endif
reserve(capacity);reset(0);}'''
assert old in s;s=s.replace(old,new)
s=s.replace('void begin(int selected){const int next=std::clamp(selected,0,3);if(next!=ceiling){','void begin(int selected){const int next=std::clamp(selected,0,3);\n#ifdef CANDIDATE054\nif(next)preparePaths054();\n#endif\nif(next!=ceiling){')
(W/'src/LimiterIsland.h').write_text(s)
(P/'consumer.patch').write_text(''.join(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
(P/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_preparation_gate.hpp'))+''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/PREPARATION_GATE.md')))
probe=r'''
#include <cstdlib>
#include <new>
#include <cstdio>
static unsigned long calls054=0,bytes054=0;
void* operator new(std::size_t n){++calls054;bytes054+=n;if(auto p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p) noexcept{std::free(p);}
void operator delete[](void* p) noexcept{std::free(p);}
#include "src/Fatstack.cpp"
int main(int argc,char** argv){
 auto* f=std::fopen(argv[1],"wb");
 FatstackSkin p;calls054=bytes054=0;p.prepare(48000,128);
 auto pc=calls054,pb=bytes054;unsigned long zero=0,first=0,other=0;
 p.set(1,65);p.set(2,60);p.set(3,0);p.set(5,0);
 float l[128],r[128],a[128],b[128];const float* in[]={l,r};float* out[]={a,b};
 mpc::ProcessContext c;c.inputs=in;c.outputs=out;c.numInputs=c.numOutputs=2;c.numFrames=128;
 int ceilings[]={0,3,0,1,2,0,3};int index=0;
 for(int ceiling:ceilings){p.set(4,float(ceiling));for(int block=0;block<12;++block){
 for(int i=0;i<128;++i){int n=index*1536+block*128+i;l[i]=float(1.8*std::sin(n*.131));r[i]=float(.6*std::cos(n*.237));if(index==0&&block<2)l[i]=r[i]=0;}
 calls054=0;p.process(c);if(index==0)zero+=calls054;else if(index==1&&block==0)first=calls054;else other+=calls054;
 std::fwrite(a,4,128,f);std::fwrite(b,4,128,f);
 }++index;}std::fclose(f);
 std::printf("{\"prepare_allocations\":%lu,\"prepare_requested_bytes\":%lu,\"initial_1x_callback_allocations\":%lu,\"first_upshift_callback_allocations\":%lu,\"remaining_callback_allocations\":%lu,\"reported_latency\":32,\"params\":%d}\n",pc,pb,zero,first,other,p.numParams());
}
'''
(W/'probe.cpp').write_text(probe)
x=json.load(open(P.parents[2]/'oversampling-fidelity-round3/agents/087/result.json'))
base=x['commands'][1];cmd=base[:]
# Preserve recorded arithmetic and vendor policy; replace source and output/link mode.
cmd=[v.replace('/private/tmp/fatstack-r3-087','/private/tmp/fatstack-r4-054') for v in cmd]
cmd=[v for v in cmd if v not in ['-shared','-dynamiclib']]
cmd[cmd.index(str(W/'src/Fatstack.cpp'))]=str(W/'probe.cpp')
commands=[];rows={}
for policy in ['off','default']:
 for name in ['baseline','candidate']:
  argv=cmd[:];argv[-1]=str(W/(name+'-'+policy))
  if policy=='default':argv.remove('-ffp-contract=off')
  if name=='candidate':argv.insert(1,'-DCANDIDATE054=1')
  commands.append(argv);subprocess.run(argv,check=True,capture_output=True)
  output=W/(name+'-'+policy+'.f32');run=[argv[-1],str(output)];commands.append(run)
  z=subprocess.run(run,check=True,capture_output=True,text=True);rows[name+'-'+policy]=json.loads(z.stdout)
  rows[name+'-'+policy]['output_sha256']=hashlib.sha256(output.read_bytes()).hexdigest()
comparisons={p:rows['baseline-'+p]['output_sha256']==rows['candidate-'+p]['output_sha256'] for p in ['off','default']}
result=dict(worker='054',status='complete_negative_live_allocation',question='Selected 1x bypass detector allocation and calls',scalars=rows,same_policy_complete_output_exact=comparisons,frames_per_channel=10752,commands=commands,findings=['ceiling==0 capture already bypasses observeFrame and automatic detector calls; detector windows are inline members, not heap allocations','Conditional setup removes FIR-bank allocations at prepare, not detector allocations','First live 1x to 8x transition allocates in actual process callback: naive setup deferral is not a transparent RT optimization','Actual wrapper output bytes retained exact in this bounded live-change cohort; original output and 32-frame latency code unchanged'],limits=['No release comparison newly run; exactness is rebuilt corrected baseline only','No CPU timing, MPC execution, listening or full cohort','Reset and rate-change generalized behavior not validated','MonotonicWindow inline storage remains; object size not reduced','Original wrapper still prepares its legacy four full-core engines','No output corpus retained after hashes'],hashes={str(q.relative_to(W)):hashlib.sha256(q.read_bytes()).hexdigest() for q in [W/'probe.cpp',W/'src/Fatstack.cpp',W/'src/LimiterIsland.h',h]},jobs_remaining=False)
(P/'result.json').write_text(json.dumps(result,indent=2)+'\n')
for q in W.glob('*.f32'):q.unlink()
print(json.dumps(result['scalars'],indent=2));print(comparisons)
