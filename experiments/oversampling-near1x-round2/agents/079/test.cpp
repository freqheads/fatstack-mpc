#include <mpc_plugin.h>
#include <dlfcn.h>
#include <cassert>
#include <cstring>
#include <cmath>
#include <iostream>
#include <fstream>
using Bytes=std::vector<uint8_t>;
VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
AEffect* open(const char* path){auto l=dlopen(path,RTLD_NOW|RTLD_LOCAL);assert(l);auto f=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(l,"VSTPluginMain"));assert(f);auto e=f(host);assert(e);e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,128,nullptr,0);return e;}
Bytes chunk(AEffect* e){void* p=nullptr;auto n=e->dispatcher(e,effGetChunk,0,0,&p,0);assert(n>0);return Bytes((uint8_t*)p,(uint8_t*)p+n);}
bool load(AEffect*e,const Bytes&b){return e->dispatcher(e,effSetChunk,0,b.size(),const_cast<uint8_t*>(b.data()),0)!=0;}
bool adaptive(const Bytes& b){return b.size()>=6&&memcmp(b.data()+b.size()-6,"FSAC",4)==0&&b.back()==1;}
int main(){const char* cand="/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib";const char* rel="/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib";auto a=open(cand),b=open(rel);assert(a->numParams==17&&b->numParams==17&&a->numPrograms==7&&b->numPrograms==7);assert(a->initialDelay==32);
auto pa=mpc::detail::self(a),pb=mpc::detail::self(b);int schema=0,factory=0,invalid=0;for(int i=0;i<17;++i){auto&x=pa->param(i);auto&y=pb->param(i);assert(x.id==y.id&&x.name==y.name&&x.kind==y.kind&&x.min==y.min&&x.max==y.max&&x.automatable==y.automatable);++schema;}
auto fresh=chunk(a);assert(adaptive(fresh)); b->setParameter(b,4,1);b->setParameter(b,0,.25);b->setParameter(b,1,.55);b->setParameter(b,2,.48);auto legacy=chunk(b);assert(load(a,legacy));assert(!adaptive(chunk(a)));auto live=chunk(a);for(size_t n=0;n<live.size();++n){Bytes bad(live.begin(),live.begin()+n);assert(!load(a,bad));++invalid;}assert(chunk(a)==live);
auto bad=fresh;bad[bad.size()-2]=99;assert(!load(a,bad));assert(chunk(a)==live);++invalid;
std::ofstream inputs("/private/tmp/fatstack-r2-079/input.bin",std::ios::binary);uint64_t words=0,unequal=0;float il[128],ir[128],al[128],ar[128],bl[128],br[128];float*in[]={il,ir};float*oa[]={al,ar};float*ob[]={bl,br};
for(int k=0;k<70;++k){if(k%5==0){for(auto e:{a,b}){e->setParameter(e,4,float((k/5)%4)/3);e->setParameter(e,3,float((k/5)%7)/6);e->setParameter(e,6,float((k/5)%5)/4);}}for(int n=0;n<128;++n){il[n]=float(.7*sin((k*128+n)*.137));ir[n]=float(.37*cos((k*128+n)*.193));}inputs.write(reinterpret_cast<char*>(il),sizeof(il));inputs.write(reinterpret_cast<char*>(ir),sizeof(ir));for(auto e:{a,b})e->processReplacing(e,in,e==a?oa:ob,128);for(int n=0;n<128;++n){words+=2;unequal+=memcmp(al+n,bl+n,4)!=0;unequal+=memcmp(ar+n,br+n,4)!=0;}}assert(unequal==0);
// Factory program selection preserves current graph lineage and Output trim.
for(bool line:{false,true}){assert(load(a,line?fresh:legacy));for(int p=0;p<7;++p){a->setParameter(a,0,.25);a->dispatcher(a,effSetProgram,0,p,nullptr,0);assert(a->getParameter(a,0)==.25f);assert(a->getParameter(a,4)==0);assert(adaptive(chunk(a))==line);++factory;}}
// All seven editable parameters restore from an actual new-version SDK chunk.
for(int i=0;i<7;++i)a->setParameter(a,i,float(i+1)/8);auto saved=chunk(a);float values[7];for(int i=0;i<7;++i){values[i]=a->getParameter(a,i);a->setParameter(a,i,0);}assert(load(a,saved));for(int i=0;i<7;++i)assert(a->getParameter(a,i)==values[i]);
std::cout<<"{\"schema_ids\":"<<schema<<",\"factory_lineage_trim_cases\":"<<factory<<",\"invalid_chunks_rejected\":"<<invalid<<",\"legacy_automation_words\":"<<words<<",\"unequal_words\":"<<unequal<<",\"editable_roundtrips\":7,\"factory_lineage_retained\":true}"<<std::endl;for(auto e:{a,b})e->dispatcher(e,effClose,0,0,nullptr,0);
}
