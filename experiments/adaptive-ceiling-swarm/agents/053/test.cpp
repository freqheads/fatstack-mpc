#include "/private/tmp/fatstack-swarm-053/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 auto make=[](){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;return e;};
 auto* a=make();auto* b=make();auto* x=static_cast<FatstackSkin*>(mpc::detail::self(a));auto* y=static_cast<FatstackSkin*>(mpc::detail::self(b));
 assert(a->numParams==17&&b->numParams==17);for(int i=0;i<17;++i)assert(x->param(i).id==ids[i]&&y->param(i).id==ids[i]);
 int roundtrips=0,unequal=0,byteUnequal=0;float maxDelta=0;std::cerr<<"mismatches:";
 for(int mode=0;mode<2;++mode)for(int factor=0;factor<4;++factor){
 x->pendingAdaptive=mode;
 for(int i=0;i<17;++i)a->setParameter(a,i,float((i+factor)%9)/8);
 a->setParameter(a,4,float(factor)/3);
 float before[17];for(int i=0;i<17;++i)before[i]=a->getParameter(a,i);
 void* raw=nullptr;auto n=a->dispatcher(a,effGetChunk,0,0,&raw,0);assert(n>6);
 std::vector<uint8_t> data((uint8_t*)raw,(uint8_t*)raw+n);
 assert(!memcmp(data.data()+n-6,"FSAC",4)&&data[n-2]==1&&data[n-1]==mode);
 assert(b->dispatcher(b,effSetChunk,0,n,data.data(),0));
 for(int i=0;i<17;++i)if(b->getParameter(b,i)!=before[i]){++unequal;maxDelta=std::max(maxDelta,std::abs(b->getParameter(b,i)-before[i]));std::cerr<<" mode="<<mode<<" factor="<<factor<<" id="<<ids[i]<<" before="<<before[i]<<" after="<<b->getParameter(b,i)<<";";}
 assert(y->pendingAdaptive==bool(mode));y->reset();assert(y->adaptiveGraph==bool(mode));
 void* raw2=nullptr;auto n2=b->dispatcher(b,effGetChunk,0,0,&raw2,0);if(n!=n2||memcmp(data.data(),raw2,n))++byteUnequal;++roundtrips;
 }
 int presets=0;
 for(int p=0;p<a->numPrograms;++p){a->setParameter(a,0,.75);float trim=a->getParameter(a,0);a->dispatcher(a,effSetProgram,0,p,nullptr,0);assert(x->get(4)==0);assert(a->getParameter(a,0)==trim);++presets;}
 for(auto* e:{a,b})e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"roundtrips\":"<<roundtrips<<",\"unequal_values\":"<<unequal<<",\"max_normalized_delta\":"<<maxDelta<<",\"unequal_chunks\":"<<byteUnequal<<",\"stable_parameter_ids\":17,\"presets_1x\":"<<presets<<",\"output_trim_preserved\":true,\"chunk_byte_identical\":false,\"passed\":false}\n";
}
