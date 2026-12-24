#include "/private/tmp/fatstack-r3-balanced/src/Fatstack.cpp"
#include <cassert>
#include <dlfcn.h>
#include <iostream>
int main(){
 FatstackSkin s; s.prepare(48000,128);assert(s.adaptiveGraph);assert(s.numParams()==17);
 s.set(4,3);auto fresh=s.internalSaveState();assert(fresh.size()>10);
 s.pendingAdaptive=false;assert(s.stageChunk(fresh.data(),fresh.size()));assert(s.internalLoadState(fresh.data(),fresh.size()));s.reset();assert(s.adaptiveGraph&&s.get(4)==3);
 auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 assert(s.stageChunk(old.data(),old.size()));assert(s.internalLoadState(old.data(),old.size()));s.reset();assert(!s.adaptiveGraph&&s.get(4)==3);
 auto savedLegacy=s.internalSaveState();assert(savedLegacy.back()==0);
 assert(s.stageChunk(fresh.data(),fresh.size()));assert(s.internalLoadState(fresh.data(),fresh.size()));s.reset();assert(s.adaptiveGraph);
 // Empty extras after an adaptive load must explicitly select the legacy graph.
 assert(s.stageChunk(old.data(),old.size()));assert(s.internalLoadState(old.data(),old.size()));s.reset();assert(!s.adaptiveGraph);
 auto bad=fresh;bad[bad.size()-2]=99;float before=s.get(4);assert(!s.stageChunk(bad.data(),bad.size()));assert(s.get(4)==before&&!s.pendingAdaptive);
 // Actual SDK dispatch, not only direct extra-state model.
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 assert(e->dispatcher(e,effSetChunk,0,old.size(),old.data(),0));auto* p=static_cast<FatstackSkin*>(mpc::detail::self(e));p->prepare(48000,128);p->reset();assert(!p->adaptiveGraph);
 assert(e->dispatcher(e,effSetChunk,0,fresh.size(),fresh.data(),0));p->reset();assert(p->adaptiveGraph);
 assert(!e->dispatcher(e,effSetChunk,0,bad.size(),bad.data(),0));assert(p->pendingAdaptive);
 e->dispatcher(e,effClose,0,0,nullptr,0);
 void* lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW|RTLD_LOCAL);assert(lib);
 auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);
 auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
 AEffect* ref=entry(cb);auto* candidate=mpc::detail::createEffect(new FatstackSkin(),cb);candidate->dispatcher=&fatstackSkinDispatcher;
 for(auto* fx:{ref,candidate}){fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,48000);fx->dispatcher(fx,effSetBlockSize,0,128,nullptr,0);}
 ref->setParameter(ref,4,1);ref->setParameter(ref,1,.55);ref->setParameter(ref,2,.48);
 void* chunk=nullptr;auto bytes=ref->dispatcher(ref,effGetChunk,0,0,&chunk,0);assert(bytes>0);
 std::vector<uint8_t> released(static_cast<uint8_t*>(chunk),static_cast<uint8_t*>(chunk)+bytes);
 for(auto* fx:{ref,candidate})assert(fx->dispatcher(fx,effSetChunk,0,released.size(),released.data(),0));
 float inL[128],inR[128],aL[128],aR[128],bL[128],bR[128];float* in[]={inL,inR};float* a[]={aL,aR};float* b[]={bL,bR};uint64_t words=0,unequal=0;
 for(int block=0;block<48;++block){if(block%7==0)for(auto* fx:{ref,candidate})fx->setParameter(fx,4,float((block/7)%4)/3);
 for(int i=0;i<128;++i){inL[i]=float(.4*std::sin((block*128+i)*.131));inR[i]=-inL[i];}
 ref->processReplacing(ref,in,a,128);candidate->processReplacing(candidate,in,b,128);
 for(int i=0;i<128;++i){words+=2;unequal+=std::memcmp(aL+i,bL+i,4)!=0;unequal+=std::memcmp(aR+i,bR+i,4)!=0;}}
 assert(unequal==0);assert(!static_cast<FatstackSkin*>(mpc::detail::self(candidate))->adaptiveGraph);
 for(auto* fx:{ref,candidate})fx->dispatcher(fx,effClose,0,0,nullptr,0);dlclose(lib);
 
 // Integrated adaptive routes, actual core processing, explicit ceiling drops.
 FatstackSkin adaptive;adaptive.prepare(48000,128);adaptive.set(1,30);adaptive.set(2,20);adaptive.set(3,-6);adaptive.set(5,0);
 uint64_t routeChecks=0;for(int ceiling:{3,2,1,3,0,2,1}){adaptive.set(4,float(ceiling));mpc::ProcessContext c;c.inputs=const_cast<const float**>(in);c.outputs=b;c.numInputs=c.numOutputs=2;c.numFrames=128;
 for(int block=0;block<110;++block){for(int n=0;n<128;++n){inL[n]=inR[n]=float(.001*std::sin((block*128+n)*.13));}adaptive.process(c);assert(adaptive.routeWithinCeiling());++routeChecks;}
 }
 assert(adaptive.monoSharedFrames()>0);std::cerr<<"mono_shared_frames="<<adaptive.monoSharedFrames()<<"\n";
 uint64_t guard[9];for(auto&x:guard)x=0x123456789abcdef0ULL;adaptive.copyIslandCounters(guard+1);assert(guard[0]==0x123456789abcdef0ULL&&guard[8]==0x123456789abcdef0ULL);
 std::cerr<<"route_ceiling_checks="<<routeChecks<<" counter_guard=true\n";
 std::cerr<<"released_chunk_automation_words="<<words<<" unequal="<<unequal<<"\n";
 std::cout<<"{\"assertions\":21,\"actual_sdk_chunk_dispatch\":true,\"passed\":true}\n";
return 0;
}
