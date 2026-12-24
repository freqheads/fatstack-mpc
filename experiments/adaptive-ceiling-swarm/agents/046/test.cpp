#include "/private/tmp/fatstack-swarm-046/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 auto make=[](){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,1,nullptr,0);auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,1);e->setParameter(e,4,1);s->reset();return e;};
 auto*a=make();auto*b=make();auto*x=static_cast<FatstackSkin*>(mpc::detail::self(a));auto*y=static_cast<FatstackSkin*>(mpc::detail::self(b));float z=0,l=0,r=0;float*in[]={&z,&z};float*out[]={&l,&r};
 int search=0;while(x->auditRemaining()==0&&search++<48000)a->processReplacing(a,in,out,1);assert(x->auditRemaining()==511);
 int cases=0,wrongMode=0,staleFade=0,popupReset=0,chunkUnequal=0,phaseChunkUnequal=0,nonfinite=0;std::vector<uint8_t>first;
 for(int phase=511;phase>=0;--phase){assert(x->auditRemaining()==phase);a->setParameter(a,16,1);void*raw=nullptr;auto n=a->dispatcher(a,effGetChunk,0,0,&raw,0);std::vector<uint8_t>data((uint8_t*)raw,(uint8_t*)raw+n);if(first.empty())first=data;else if(first!=data)++phaseChunkUnequal;
 assert(n>6&&!memcmp(data.data()+n-6,"FSAC",4)&&data[n-2]==1&&data[n-1]==1);
 assert(b->dispatcher(b,effSetChunk,0,n,data.data(),0));y->reset();
 if(!y->adaptiveGraph||!y->pendingAdaptive||y->auditMode()!=3||b->getParameter(b,4)!=1)++wrongMode;
 if(y->auditRemaining()!=0)++staleFade;if(b->getParameter(b,16)!=a->getParameter(a,16))++popupReset;
 void*raw2=nullptr;auto n2=b->dispatcher(b,effGetChunk,0,0,&raw2,0);if(n!=n2||memcmp(data.data(),raw2,n))++chunkUnequal;
 b->processReplacing(b,in,out,1);if(!std::isfinite(l)||!std::isfinite(r))++nonfinite;++cases;if(phase)a->processReplacing(a,in,out,1);
 }
 for(auto*e:{a,b})e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"fade_phase_cases\":"<<cases<<",\"source_chunks_differ_across_phases\":"<<phaseChunkUnequal<<",\"wrong_restored_modes\":"<<wrongMode<<",\"restored_transient_fades\":"<<staleFade<<",\"popup_resets\":"<<popupReset<<",\"unequal_roundtrip_chunks\":"<<chunkUnequal<<",\"nonfinite_render_pairs\":"<<nonfinite<<",\"search_frames\":"<<search<<"}\n";
 return wrongMode||staleFade||phaseChunkUnequal||nonfinite;
}
