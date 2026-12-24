#include "/private/tmp/fatstack-swarm-075/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
float value(const std::vector<uint8_t>&s,int index,bool norm){size_t p=12;for(int i=0;i<=index;++i){p+=1+s[p];float v;std::memcpy(&v,s.data()+p+(norm?4:0),4);p+=8;if(i==index)return v;}return -1;}
int main(){std::cout<<"{\"cases\":[";
for(int choice=0;choice<4;++choice){auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));
e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,128,nullptr,0);e->setParameter(e,4,float(choice)/3);s->prepare(48000,128);s->reset();auto before=s->internalSaveState();float z[128]={},l[128],r[128];float*in[]={z,z};float*out[]={l,r};uint64_t a[7]={},b[7]={};
for(int i=0;i<160;++i){s->copyIslandCounters(a);e->processReplacing(e,in,out,128);s->copyIslandCounters(b);}
auto after=s->internalSaveState();assert(before==after);assert(value(after,4,false)==choice);assert(std::abs(value(after,4,true)-float(choice)/3)<1e-6);assert(after.back()==1);char display[128]={};e->dispatcher(e,effGetParamDisplay,4,0,display,0);assert(std::string(display)==std::to_string(1<<choice)+"x");
e->setParameter(e,4,float((choice+1)%4)/3);assert(e->dispatcher(e,effSetChunk,0,after.size(),after.data(),0));s->reset();assert(s->adaptiveGraph);assert(s->get(4)==choice);assert(std::abs(e->getParameter(e,4)-float(choice)/3)<1e-6);
if(choice)std::cout<<",";std::cout<<"{\"ceiling\":"<<(1<<choice)<<",\"serialized_plain\":"<<value(after,4,false)<<",\"serialized_normalized\":"<<value(after,4,true)<<",\"display\":\""<<display<<"\",\"last_selected_frame_deltas\":["<<b[0]-a[0]<<","<<b[1]-a[1]<<","<<b[2]-a[2]<<","<<b[3]-a[3]<<"],\"chunk_unchanged_after_processing\":true,\"chunk_bytes\":"<<after.size()<<",\"roundtrip_pass\":true}";e->dispatcher(e,effClose,0,0,nullptr,0);}
std::cout<<"],\"passed\":true}\n";}
