#include "/private/tmp/fatstack-swarm-059/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){std::cout<<"{\"cases\":[";int k=0;
for(int choice=0;choice<4;++choice){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));
e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,128,nullptr,0);e->setParameter(e,4,float(choice)/3);s->prepare(48000,128);s->reset();
float z[128]={},l[128],r[128];float*in[]={z,z};float*out[]={l,r};
if(k++)std::cout<<",";std::cout<<"{\"ceiling\":"<<(1<<choice)<<",\"trace\":[";
for(int b=0;b<160;++b){uint64_t before[7]={},after[7]={};s->copyIslandCounters(before);e->processReplacing(e,in,out,128);s->copyIslandCounters(after);assert(s->get(4)==choice);assert(std::abs(e->getParameter(e,4)-float(choice)/3)<1e-6);char text[128]={};e->dispatcher(e,effGetParamDisplay,4,0,text,0);assert(std::string(text)==std::to_string(1<<choice)+"x");int effective=-1;int modes=0;for(int j=0;j<4;++j)if(after[j]>before[j]){effective=j;++modes;}assert(effective>=0&&effective<=choice);
if(b==0||b==93||b==94||b==95||b==159||modes>1){if(b)std::cout<<",";std::cout<<"{\"block\":"<<b<<",\"normalized_readback\":"<<e->getParameter(e,4)<<",\"display\":\""<<text<<"\",\"largest_counter_mode_factor\":"<<(1<<effective)<<",\"counter_frame_deltas\":["<<(after[0]-before[0])<<","<<(after[1]-before[1])<<","<<(after[2]-before[2])<<","<<(after[3]-before[3])<<"]}";}}
std::cout<<"]}";e->dispatcher(e,effClose,0,0,nullptr,0);}
std::cout<<"],\"passed\":true,\"blocks_checked\":640}\n";}
