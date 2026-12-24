#include "/private/tmp/fatstack-swarm-052/src/Fatstack.cpp"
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
 uint64_t words=0,unequal=0,writes=0,roundtrips=0,blocks=0;
 for(int rate:{44100,48000,96000})for(int blockSize:{1,37,128,511}){
 for(auto* fx:{ref,candidate}){fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,float(rate));fx->dispatcher(fx,effSetBlockSize,0,blockSize,nullptr,0);}
 ref->setParameter(ref,4,1);ref->setParameter(ref,1,.55);ref->setParameter(ref,2,.48);
 void* chunk=nullptr;auto bytes=ref->dispatcher(ref,effGetChunk,0,0,&chunk,0);assert(bytes>0);
 std::vector<uint8_t> released(static_cast<uint8_t*>(chunk),static_cast<uint8_t*>(chunk)+bytes);
 for(auto* fx:{ref,candidate})assert(fx->dispatcher(fx,effSetChunk,0,released.size(),released.data(),0));
 auto* skin=static_cast<FatstackSkin*>(mpc::detail::self(candidate));assert(!skin->pendingAdaptive);
 std::vector<float> inL(blockSize),inR(blockSize),aL(blockSize),aR(blockSize),bL(blockSize),bR(blockSize);
 float* in[]={inL.data(),inR.data()};float* a[]={aL.data(),aR.data()};float* b[]={bL.data(),bR.data()};
 for(int block=0;block<64;++block){
 // Repeated legacy factor automation plus other historic parameters.
 for(auto* fx:{ref,candidate}){fx->setParameter(fx,4,float(block%4)/3);fx->setParameter(fx,1,float(block%11)/10);fx->setParameter(fx,2,float(block%9)/8);}writes+=3;
 assert(!skin->pendingAdaptive);
 if(block==31){
 void* state=nullptr;auto count=candidate->dispatcher(candidate,effGetChunk,0,0,&state,0);assert(count>6);
 std::vector<uint8_t> saved(static_cast<uint8_t*>(state),static_cast<uint8_t*>(state)+count);
 assert(saved.back()==0);assert(saved[saved.size()-2]==1);
 // The tagged legacy roundtrip must also remain fixed. Load same parameters
 // into the reference so both reset their DSP state together.
 for(auto* fx:{ref,candidate})assert(fx->dispatcher(fx,effSetChunk,0,saved.size(),saved.data(),0));
 assert(!skin->pendingAdaptive);++roundtrips;
 }
 for(int i=0;i<blockSize;++i){inL[i]=float(.4*std::sin((block*blockSize+i)*.131));inR[i]=-inL[i];}
 ref->processReplacing(ref,in,a,blockSize);candidate->processReplacing(candidate,in,b,blockSize);
 for(int i=0;i<blockSize;++i){words+=2;unequal+=std::memcmp(aL.data()+i,bL.data()+i,4)!=0;unequal+=std::memcmp(aR.data()+i,bR.data()+i,4)!=0;}++blocks;
 assert(!skin->adaptiveGraph&&!skin->pendingAdaptive);
 }
 }
 assert(unequal==0);
 for(auto* fx:{ref,candidate})fx->dispatcher(fx,effClose,0,0,nullptr,0);dlclose(lib);
 std::cout<<"{\"cases\":12,\"blocks\":"<<blocks<<",\"parameter_writes_per_plugin\":"<<writes<<",\"tagged_legacy_roundtrips\":"<<roundtrips<<",\"float_words\":"<<words<<",\"unequal_words\":"<<unequal<<",\"legacy_graph_stayed_fixed\":true,\"passed\":true}\n";
}
