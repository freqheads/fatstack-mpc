#include "mpc_plugin.h"
#include <dlfcn.h>
#include <iostream>
#include <iomanip>
#include <stdexcept>
static VstIntPtr callback(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib){std::cerr<<dlerror();return 3;}
 auto entry=(AEffect*(*)(audioMasterCallback))dlsym(lib,"VSTPluginMain");if(!entry)return 4;
 auto*e=entry(callback);auto*p=mpc::detail::self(e);
 std::cout<<std::setprecision(17)<<"{\"count\":"<<e->numParams<<",\"latency\":"<<e->initialDelay<<",\"parameters\":[";
 for(int i=0;i<e->numParams;++i){const auto&q=p->param(i);char name[256]={};e->dispatcher(e,effGetParamName,i,0,name,0);
 if(i)std::cout<<',';
 std::cout<<"{\"index\":"<<i<<",\"id\":\""<<q.id<<"\",\"name\":\""<<q.name<<"\",\"host_name\":\""<<name<<"\",\"min\":"<<q.min<<",\"max\":"<<q.max<<",\"default_plain\":"<<q.def<<",\"default_normalized\":"<<e->getParameter(e,i)<<",\"automatable\":"<<(q.automatable?"true":"false")<<",\"samples\":[";
 bool first=true;for(float n:{0.f,.25f,.5f,2.f/3.f,.75f,1.f}){e->setParameter(e,i,n);if(!first)std::cout<<',';first=false;std::cout<<"{\"requested\":"<<n<<",\"readback\":"<<e->getParameter(e,i)<<",\"physical\":"<<p->get(i)<<"}";}
 e->setParameter(e,i,q.toNormalised(q.def));std::cout<<"]}";
 }
 std::cout<<"]}\n";e->dispatcher(e,effClose,0,0,nullptr,0);dlclose(lib);
}
