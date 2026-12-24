#include <cstdint>
static uint64_t snap[5];
#include "/private/tmp/fatstack-swarm-049/src/Fatstack.cpp"
#include <iostream>
#include <cstring>
struct Record {std::vector<float> audio;std::vector<uint64_t> trace;};
AEffect* create(int rate,int block,int id){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;e->dispatcher(e,effSetSampleRate,0,0,nullptr,rate);e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(rate,block);e->setParameter(e,4,1.f);e->setParameter(e,1,.2f+.25f*id);s->reset();return e;}
void step(AEffect* e,int id,int k,int block,Record& rec){
 if(k==90+id*11)e->setParameter(e,4,(id+1)/3.f);
 if(k==140+id*7)static_cast<FatstackSkin*>(mpc::detail::self(e))->reset();
 if(k==175)e->setParameter(e,4,1.f);
 float l[511],r[511],ol[511],orr[511];
 for(int n=0;n<block;++n){int t=k*block+n;float amp=id==0?.00001f:(id==1?.8f:(k<120?0.f:.5f));l[n]=amp*float(std::sin(t*(.017+.12*id)));r[n]=id==1?-l[n]:l[n]*.7f;}
 float* in[]={l,r};float* out[]={ol,orr};e->processReplacing(e,in,out,block);
 for(int n=0;n<block;++n){rec.audio.push_back(ol[n]);rec.audio.push_back(orr[n]);}
 rec.trace.insert(rec.trace.end(),snap,snap+5);
}
int main(){uint64_t words=0,bad=0,tracewords=0,tracebad=0,nonfinite=0;int cases=0;
for(int rate:{48000,96000})for(int block:{37,511}){
 Record ref[3],actual[3];
 for(int id=0;id<3;++id){auto* e=create(rate,block,id);for(int k=0;k<240;++k)step(e,id,k,block,ref[id]);e->dispatcher(e,effClose,0,0,nullptr,0);}
 AEffect* es[3];for(int id=0;id<3;++id)es[id]=create(rate,block,id);
 for(int k=0;k<240;++k)for(int p=0;p<3;++p){int id=(k%2)?2-p:p;step(es[id],id,k,block,actual[id]);}
 for(int id=0;id<3;++id){for(size_t n=0;n<ref[id].audio.size();++n){++words;bad+=std::memcmp(&ref[id].audio[n],&actual[id].audio[n],4)!=0;nonfinite+=!std::isfinite(actual[id].audio[n]);}for(size_t n=0;n<ref[id].trace.size();++n){++tracewords;tracebad+=ref[id].trace[n]!=actual[id].trace[n];}es[id]->dispatcher(es[id],effClose,0,0,nullptr,0);++cases;}}
std::cout<<"{\"instance_cases\":"<<cases<<",\"float_words\":"<<words<<",\"unequal_words\":"<<bad<<",\"certificate_trace_words\":"<<tracewords<<",\"unequal_trace_words\":"<<tracebad<<",\"nonfinite_words\":"<<nonfinite<<"}\n";return bad||tracebad||nonfinite;}
