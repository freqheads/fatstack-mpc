// FATSTACK frozen076 physical controls and exact sample-index events. No clocks.
#include "mpc_vst2_abi.h"
#include <dlfcn.h>
#include <vector>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <cmath>
#include <stdexcept>
#include <algorithm>
static void req(bool b,const char*s){if(!b)throw std::runtime_error(s);}
static VstIntPtr callback(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
int main(int argc,char**v){try{
 req(argc==10,"plugin rate block factor events frames trace count");int rate=std::stoi(v[2]),block=std::stoi(v[3]),factor=std::stoi(v[4]),events=std::stoi(v[5]),n=std::stoi(v[6]);
 req(block==1,"Diagnostic requires callback1");std::vector<float>x(2*n),y(2*n);std::cin.read((char*)x.data(),x.size()*4);req(std::cin.gcount()==long(x.size()*4),"short input");
 void*l=dlopen(v[1],RTLD_NOW|RTLD_LOCAL);if(!l)throw std::runtime_error(dlerror());auto entry=(AEffect*(*)(audioMasterCallback))dlsym(l,"VSTPluginMain");req(entry,"entry");auto*e=entry(callback);req(e&&e->numParams==17,"schema");e->dispatcher(e,effOpen,0,0,nullptr,0);e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
 float controls[]={24.f/36.f,.9f,.7f,42.f/72.f,float(factor)/3.f,0.f,1.f};for(int p=0;p<7;++p)e->setParameter(e,p,controls[p]);
 std::ofstream t(v[7]);t<<std::setprecision(17)<<"{\"normalized_readback\":[";for(int p=0;p<7;++p){float q=e->getParameter(e,p);req(std::abs(q-controls[p])<1e-6,"readback");if(p)t<<',';t<<q;}t<<"],\"latency\":"<<e->initialDelay<<",\"events\":[";req(e->initialDelay==32,"latency");
 e->dispatcher(e,effMainsChanged,0,1,nullptr,0);std::vector<float>a(block),b(block),c(block),d(block);float*in[]={a.data(),b.data()},*out[]={c.data(),d.data()};
 using Snapshot=void(*)(AEffect*,double*);auto snapshot=reinterpret_cast<Snapshot>(dlsym(l,"FatstackHistoryDiagnostic"));req(snapshot,"diagnostic export");std::ofstream dump(v[9],std::ios::binary);
 const double seconds[]={.125,.431,.733,1.031};const float colors[]={0,1,.19f,.83f};int event=0;bool comma=false;
 for(int pos=0;pos<n;){if(events&&event<4&&pos==int(std::floor(seconds[event]*rate))){e->setParameter(e,2,colors[event]);float q=e->getParameter(e,2);req(std::abs(q-colors[event])<1e-6,"event readback");if(comma)t<<',';comma=true;t<<"{\"sample\":"<<pos<<",\"Color\":"<<q*100<<'}';++event;}
 int count=std::min(block,n-pos);if(events&&event<4)count=std::min(count,int(std::floor(seconds[event]*rate))-pos);req(count>0,"event order");for(int j=0;j<count;++j){a[j]=x[2*(pos+j)];b[j]=x[2*(pos+j)+1];}e->processReplacing(e,in,out,count);double values[18];snapshot(e,values);dump.write(reinterpret_cast<char*>(values),sizeof(values));for(int j=0;j<count;++j){req(std::isfinite(c[j])&&std::isfinite(d[j]),"nonfinite");y[2*(pos+j)]=c[j];y[2*(pos+j)+1]=d[j];}pos+=count;}
 t<<"]}\n";e->dispatcher(e,effMainsChanged,0,0,nullptr,0);e->dispatcher(e,effClose,0,0,nullptr,0);dlclose(l);std::cout.write((char*)y.data(),y.size()*4);
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
