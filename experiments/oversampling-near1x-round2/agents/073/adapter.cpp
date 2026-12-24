#include <mpc_plugin.h>
#include <dlfcn.h>
#include <cassert>
#include <fstream>
#include <iostream>
#include <cstring>
using Bytes=std::vector<uint8_t>;
VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
AEffect* make(const char* path,int block){void*l=dlopen(path,RTLD_NOW|RTLD_LOCAL);assert(l);auto fn=(AEffect*(*)(audioMasterCallback))dlsym(l,"VSTPluginMain");assert(fn);auto*e=fn(host);assert(e);e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);return e;}
Bytes save(AEffect*e){void*p=nullptr;auto n=e->dispatcher(e,effGetChunk,0,0,&p,0);assert(n>0);return Bytes((uint8_t*)p,(uint8_t*)p+n);}
int main(int argc,char**argv){assert(argc==9);int block=atoi(argv[3]),factor=atoi(argv[4]);float mix=atof(argv[5]),aut=atof(argv[6]),trim=atof(argv[7]);bool restore=atoi(argv[8]);auto*a=make(argv[1],block);float vals[]={trim,.73f,.61f,.57f,factor/3.f,aut,mix};for(int i=0;i<7;i++)a->setParameter(a,i,vals[i]);if(std::abs(trim-2.f/3.f)<1e-6f)mpc::detail::self(a)->set(0,0);auto c=save(a);auto*b=make(argv[1],block);assert(b->dispatcher(b,effSetChunk,0,c.size(),c.data(),0));for(int i=0;i<7;i++)assert(a->getParameter(a,i)==b->getParameter(b,i));for(auto*e:{a,b}){e->dispatcher(e,effMainsChanged,0,1,nullptr,0);assert(e->initialDelay==32);}std::ifstream f(argv[2],std::ios::binary);std::vector<float>x;float v;while(f.read((char*)&v,4))x.push_back(v);int frames=x.size()/2;std::vector<float>l(block),r(block),ol(block),orr(block),result;float*in[]={l.data(),r.data()},*out[]={ol.data(),orr.data()};auto*e=restore?b:a;for(int at=0;at<frames;at+=block){int n=std::min(block,frames-at);for(int j=0;j<n;j++){l[j]=x[2*(at+j)];r[j]=x[2*(at+j)+1];}e->processReplacing(e,in,out,n);for(int j=0;j<n;j++){result.push_back(ol[j]);result.push_back(orr[j]);}}std::cout.write((char*)result.data(),result.size()*4);for(auto*q:{a,b})q->dispatcher(q,effClose,0,0,nullptr,0);}
