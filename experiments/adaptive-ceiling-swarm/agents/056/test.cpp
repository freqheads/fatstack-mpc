#include "/private/tmp/fatstack-swarm-056/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 auto make=[](){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;return e;};
 auto* a=make();auto* b=make();auto* x=static_cast<FatstackSkin*>(mpc::detail::self(a));auto* y=static_cast<FatstackSkin*>(mpc::detail::self(b));
 int cases=0,popup=0,bytes=0,presets=0;
 for(int mode=0;mode<2;++mode)for(int f=0;f<4;++f)for(float out:{0.f,.5f,1.f})for(float mix:{0.f,.375f,1.f})for(float ag:{0.f,1.f}){
 x->pendingAdaptive=mode;a->setParameter(a,0,out);a->setParameter(a,4,float(f)/3);a->setParameter(a,5,ag);a->setParameter(a,6,mix);a->setParameter(a,16,1);
 float before[7];for(int i=0;i<7;++i)before[i]=a->getParameter(a,i);
 void* raw=nullptr;auto n=a->dispatcher(a,effGetChunk,0,0,&raw,0);assert(n>6);std::vector<uint8_t> data((uint8_t*)raw,(uint8_t*)raw+n);
 assert(b->dispatcher(b,effSetChunk,0,n,data.data(),0));
 for(int i:{0,4,5,6})assert(b->getParameter(b,i)==before[i]);assert(y->pendingAdaptive==bool(mode));
 if(b->getParameter(b,16)!=a->getParameter(a,16))++popup;
 y->reset();assert(y->adaptiveGraph==bool(mode));for(int i:{0,4,5,6})assert(b->getParameter(b,i)==before[i]);
 void* r2=nullptr;auto n2=b->dispatcher(b,effGetChunk,0,0,&r2,0);if(n2!=n||memcmp(data.data(),r2,n))++bytes;
 ++cases;
 }
 for(int mode=0;mode<2;++mode)for(int p=0;p<a->numPrograms;++p)for(float out:{0.f,.5f,1.f}){x->pendingAdaptive=mode;a->setParameter(a,0,out);float before=a->getParameter(a,0);a->dispatcher(a,effSetProgram,0,p,nullptr,0);assert(a->getParameter(a,0)==before);++presets;}
 for(auto* e:{a,b})e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"state_cases\":"<<cases<<",\"program_output_cases\":"<<presets<<",\"target_parameter_mismatches\":0,\"popup_resets\":"<<popup<<",\"unequal_chunks\":"<<bytes<<",\"target_contract_passed\":true,\"full_chunk_identity_passed\":false}\n";
}
