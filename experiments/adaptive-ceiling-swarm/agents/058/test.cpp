#include "/private/tmp/fatstack-swarm-058/src/Fatstack.cpp"
#include <dlfcn.h>
#include <iostream>
#include <cassert>
using Bytes=std::vector<uint8_t>;
Bytes save(AEffect* e){void* p=nullptr;auto n=e->dispatcher(e,effGetChunk,0,0,&p,0);assert(n>0);return Bytes((uint8_t*)p,(uint8_t*)p+n);}
bool load(AEffect* e,Bytes b){return e->dispatcher(e,effSetChunk,0,b.size(),b.data(),0)!=0;}
int main(){
 void* lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW|RTLD_LOCAL);assert(lib);
 auto entry=(AEffect*(*)(audioMasterCallback))dlsym(lib,"VSTPluginMain");assert(entry);
 auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
 auto* old=entry(cb);auto* now=mpc::detail::createEffect(new FatstackSkin(),cb);now->dispatcher=&fatstackSkinDispatcher;
 auto* skin=(FatstackSkin*)mpc::detail::self(now);skin->prepare(48000,128);
 int cases=0,legacy=0,downgradeLost=0,paramBad=0,chunkBad=0,popup=0,reject=0;
 for(int graph=0;graph<2;++graph)for(int factor=0;factor<4;++factor){
  skin->pendingAdaptive=graph;skin->reset();now->setParameter(now,4,float(factor)/3);now->setParameter(now,1,.55f);now->setParameter(now,16,1.f);
  auto fresh=save(now);assert(load(old,fresh));auto stripped=save(old);assert(load(now,stripped));skin->reset();++cases;
  legacy+=!skin->adaptiveGraph;downgradeLost+=graph&&!skin->adaptiveGraph;
  paramBad+=now->getParameter(now,4)!=float(factor)/3;
  popup+=now->getParameter(now,16)!=1.f;chunkBad+=fresh!=save(now);
  // Restore original graph then reject unknown marker version without graph mutation.
  assert(load(now,fresh));skin->reset();auto bad=fresh;bad[bad.size()-2]=2;
  reject+=!load(now,bad)&&skin->pendingAdaptive==bool(graph);
 }
 // Released no-extra states must migrate to fixed graph for every factor.
 for(int factor=0;factor<4;++factor){old->setParameter(old,4,float(factor)/3);assert(load(now,save(old)));skin->reset();legacy+=!skin->adaptiveGraph;paramBad+=now->getParameter(now,4)!=float(factor)/3;}
 std::cout<<"{\"downgrade_roundtrips\":"<<cases<<",\"legacy_graph_loads\":"<<legacy<<",\"adaptive_intent_lost_after_released_resave\":"<<downgradeLost<<",\"factor_mismatches\":"<<paramBad<<",\"popup_resets\":"<<popup<<",\"unequal_chunks\":"<<chunkBad<<",\"unknown_marker_rejected_atomically\":"<<reject<<"}\n";
 old->dispatcher(old,effClose,0,0,nullptr,0);now->dispatcher(now,effClose,0,0,nullptr,0);dlclose(lib);
}
