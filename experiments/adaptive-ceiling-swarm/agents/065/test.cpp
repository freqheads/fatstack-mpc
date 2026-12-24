#include "/private/tmp/fatstack-swarm-050/src/Fatstack.cpp"
#include <dlfcn.h>
#include <fstream>
#include <iostream>
int main(int argc,char**argv){int rate=std::stoi(argv[1]),block=std::stoi(argv[2]),ceiling=std::stoi(argv[3]),kind=std::stoi(argv[4]);std::ifstream f(argv[5],std::ios::binary);f.seekg(0,std::ios::end);size_t n=f.tellg()/4;f.seekg(0);std::vector<float>x(n),y(n*2);f.read((char*)x.data(),n*4);
auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};AEffect*e;void*lib=nullptr;
if(kind==2){lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW|RTLD_LOCAL);if(!lib)return 3;auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));e=entry(cb);}else{e=mpc::detail::createEffect(new FatstackSkin(),cb);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));if(kind==1)s->adaptiveGraph=s->pendingAdaptive=false;}
e->dispatcher(e,effSetSampleRate,0,0,nullptr,rate);e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);e->setParameter(e,1,1);e->setParameter(e,2,1);e->setParameter(e,3,1);e->setParameter(e,4,float(ceiling)/3);
for(size_t p=0;p<n;p+=block){int count=std::min(size_t(block),n-p);float*in[]={x.data()+p,x.data()+p};float*out[]={y.data()+p,y.data()+p+n};e->processReplacing(e,in,out,count);}std::ofstream o(argv[6],std::ios::binary);o.write((char*)y.data(),y.size()*4);e->dispatcher(e,effClose,0,0,nullptr,0);if(lib)dlclose(lib);}
