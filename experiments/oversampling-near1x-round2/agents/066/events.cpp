#include "/private/tmp/fatstack-r2-066/src/Fatstack.cpp"
#include <dlfcn.h>
#include <cassert>
#include <cstdio>
int main(){auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};void*lib=dlopen("/private/tmp/fatstack-r2-059/auto.dylib",RTLD_NOW|RTLD_LOCAL);assert(lib);auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);uint64_t words=0,unequal=0,params=0,pbad=0;float inL[128],inR[128],aL[128],aR[128],bL[128],bR[128];float*in[]={inL,inR};float*a[]={aL,aR};float*b[]={bL,bR};
for(int autogain:{0,1})for(float mix:{0.f,.37f,1.f}){auto*ref=entry(cb);auto*cand=mpc::detail::createEffect(new FatstackSkin(),cb);cand->dispatcher=&fatstackSkinDispatcher;for(auto*f:{ref,cand}){f->dispatcher(f,effSetSampleRate,0,0,nullptr,48000);f->dispatcher(f,effSetBlockSize,0,128,nullptr,0);f->setParameter(f,5,autogain);f->setParameter(f,6,mix);}
for(int block=0;block<450;++block){for(auto*f:{ref,cand}){if(block%19==0){f->setParameter(f,4,float((block/19)%4)/3);f->setParameter(f,2,float((block/19)%5)/4);}if(block%31==0)f->setParameter(f,3,float((block/31)%3)/2);}
for(int n=0;n<128;++n){float v=float(.7*std::sin((block*128+n)*.13));if(block<40||block>300)v=0;if(block>=40&&block<60)v=float(IdleGate::threshold)*(n%2?std::nextafter(1.f,2.f):std::nextafter(1.f,0.f));if(block==200)v=n%2?std::numeric_limits<float>::max():-std::numeric_limits<float>::max();inL[n]=v;inR[n]=-v;}
ref->processReplacing(ref,in,a,128);cand->processReplacing(cand,in,b,128);for(int n=0;n<128;++n){words+=2;unequal+=std::memcmp(aL+n,bL+n,4)!=0;unequal+=std::memcmp(aR+n,bR+n,4)!=0;}for(int p=7;p<15;++p){++params;pbad+=ref->getParameter(ref,p)!=cand->getParameter(cand,p);}}
for(auto*f:{ref,cand})f->dispatcher(f,effClose,0,0,nullptr,0);}
printf("{\"words\":%llu,\"unequal\":%llu,\"meter_clip_checks\":%llu,\"parameter_mismatches\":%llu}\n",words,unequal,params,pbad);return unequal||pbad;}
