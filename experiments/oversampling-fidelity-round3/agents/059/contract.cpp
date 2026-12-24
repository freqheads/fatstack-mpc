#define main balanced_prior_main
#include "baseline-sdk-test.cpp"
#undef main
int main(){
 assert(balanced_prior_main()==0);
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,128);
 const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 for(int i=0;i<17;++i)assert(s->param(i).id==ids[i]);
 int factoryChecks=0,roundtrips=0;std::vector<uint8_t> fresh=s->internalSaveState();auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 for(int lineage=0;lineage<2;++lineage){auto &chunk=lineage?fresh:old;assert(e->dispatcher(e,effSetChunk,0,chunk.size(),chunk.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));
  for(int factor=0;factor<4;++factor){e->setParameter(e,4,float(factor)/3);assert(s->get(4)==factor);assert(s->pendingAdaptive==bool(lineage));auto saved=s->internalSaveState();assert(saved.back()==lineage);assert(e->dispatcher(e,effSetChunk,0,saved.size(),saved.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));++roundtrips;}
  for(int p=0;p<s->numPrograms();++p){s->set(0,-11.5f);e->dispatcher(e,effSetProgram,0,p,nullptr,0);s->reset();assert(s->get(0)==-11.5f);assert(s->pendingAdaptive==bool(lineage));assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==0);++factoryChecks;}
 }
 // Reject malformed lineages transactionally, preserving existing controls.
 assert(e->dispatcher(e,effSetChunk,0,fresh.size(),fresh.data(),0));s->reset();s->set(0,-7);int rejected=0;
 for(int mutation=0;mutation<4;++mutation){auto bad=fresh;if(mutation==0)bad.back()=2;if(mutation==1)bad[bad.size()-2]=2;if(mutation==2)bad.push_back(0);if(mutation==3)bad.resize(bad.size()-1);assert(!e->dispatcher(e,effSetChunk,0,bad.size(),bad.data(),0));assert(s->get(0)==-7&&s->pendingAdaptive);++rejected;}
 e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"new_checks\":{\"parameter_ids\":17,\"lineage_factor_roundtrips\":"<<roundtrips<<",\"factory_trim_lineage_checks\":"<<factoryChecks<<",\"invalid_chunk_rejections\":"<<rejected<<"}}\n";
}
