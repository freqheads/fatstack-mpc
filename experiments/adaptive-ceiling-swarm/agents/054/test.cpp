#include "/private/tmp/fatstack-swarm-054/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 size_t rejected=0, unchanged=0, valid=0;
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,128);s->set(4,3);s->set(1,.73f);
 auto fresh=s->internalSaveState();
 auto reject=[&](const void* raw,VstIntPtr length){auto before=s->internalSaveState();bool p=s->pendingAdaptive,g=s->adaptiveGraph;auto ret=e->dispatcher(e,effSetChunk,0,length,const_cast<void*>(raw),0);assert(!ret);++rejected;assert(before==s->internalSaveState()&&p==s->pendingAdaptive&&g==s->adaptiveGraph);++unchanged;};
 for(bool initial:{false,true}){
 s->pendingAdaptive=initial;s->reset();
 // Every proper byte prefix, including complete parameter payload with truncated extras.
 for(size_t n=0;n<fresh.size();++n)reject(fresh.data(),n);
 reject(nullptr,fresh.size());reject(fresh.data(),-1);
 auto mutate=[&](size_t pos,uint8_t value){auto b=fresh;b[pos]=value;reject(b.data(),b.size());};
 for(int i=0;i<4;++i)mutate(fresh.size()-6+i,'?');
 for(auto v:{0,2,99,255})mutate(fresh.size()-2,v);
 for(auto v:{2,3,255})mutate(fresh.size()-1,v);
 for(auto v:{0,3,255})mutate(4,v); // Unknown framing versions.
 for(int i=0;i<4;++i)mutate(i,'?');
 auto trailing=fresh;trailing.push_back(0);reject(trailing.data(),trailing.size());
 auto count=fresh;for(int i=8;i<12;++i)count[i]=255;reject(count.data(),count.size());
 auto len=fresh;len[12]=255;reject(len.data(),len.size());
 // Marker length disagrees with actual framing.
 for(auto v:{0,1,5,7,255})mutate(fresh.size()-10,v);
 for(int marker:{0,1}){auto good=fresh;good.back()=marker;assert(e->dispatcher(e,effSetChunk,0,good.size(),good.data(),0));s->reset();assert(s->adaptiveGraph==bool(marker)&&s->pendingAdaptive==bool(marker));++valid;}
 }
 e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"rejected\":"<<rejected<<",\"unchanged\":"<<unchanged<<",\"valid_markers\":"<<valid<<",\"chunk_bytes\":"<<fresh.size()<<",\"passed\":true}\n";
}
