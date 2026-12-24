#include <dsp_lab/runtime_audit_counters.hpp>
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
std::printf("{\"setup\":[");for(int i=0;i<9;++i)std::printf("%s%llu",i?",":"",(unsigned long long)setup[i]);std::printf("],\"process\":[");for(int i=0;i<9;++i)std::printf("%s%llu",i?",":"",(unsigned long long)audit082.values[i]);std::printf("]}\n");}
