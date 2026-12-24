#include "/private/tmp/fatstack-swarm-051/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 std::cout<<"{\"cases\":[";int cases=0;
 for(int rate:{44100,48000})for(int selected=0;selected<4;++selected){
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 assert(e->numParams==17&&s->numParams()==17);assert(s->adaptiveGraph&&s->pendingAdaptive);assert(s->get(4)==0);
 assert(s->param(4).id=="oversampling");
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,128,nullptr,0);
 e->setParameter(e,4,float(selected)/3);s->prepare(rate,128);s->reset();assert(s->adaptiveGraph&&s->get(4)==selected);
 float z[128]={},l[128],rr[128];float* in[]={z,z};float* out[]={l,rr};
 for(int b=0;b<160;++b)e->processReplacing(e,in,out,128);
 uint64_t c[7]={};s->copyIslandCounters(c);uint64_t total=c[0]+c[1]+c[2]+c[3];assert(total==20480);
 for(int i=selected+1;i<4;++i)assert(c[i]==0);
 if(selected==0)assert(c[0]==20480&&c[4]==0);else {assert(c[0]==0);assert(c[1]>0);if(selected>1)assert(c[selected]>0&&c[4]>0);}
 void* raw=nullptr;auto n=e->dispatcher(e,effGetChunk,0,0,&raw,0);assert(n>=6);auto* bytes=static_cast<uint8_t*>(raw);assert(std::memcmp(bytes+n-6,"FSAC",4)==0&&bytes[n-2]==1&&bytes[n-1]==1);
 if(cases++)std::cout<<",";std::cout<<"{\"rate\":"<<rate<<",\"ceiling\":"<<(1<<selected)<<",\"selected_frames\":["<<c[0]<<","<<c[1]<<","<<c[2]<<","<<c[3]<<"],\"switches\":"<<c[4]<<"}";
 e->dispatcher(e,effClose,0,0,nullptr,0);
 }
 std::cout<<"],\"case_count\":"<<cases<<",\"parameter_count\":17,\"fresh_default_factor\":1,\"adaptive_marker\":true,\"passed\":true}\n";
}
