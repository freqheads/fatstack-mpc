#include "baseline.cpp"
int main(){assert(prior_main()==0);
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr); e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e)); s->prepare(48000,128);
 const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 assert(e->numParams==17);assert(e->initialDelay==32);for(int i=0;i<17;++i)assert(s->param(i).id==ids[i]);
 auto fresh=s->internalSaveState();auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 int trips=0,presets=0;for(int lineage=0;lineage<2;++lineage){auto&chunk=lineage?fresh:old;
 assert(e->dispatcher(e,effSetChunk,0,chunk.size(),chunk.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));
 for(int factor=0;factor<4;++factor){e->setParameter(e,4,float(factor)/3);assert(s->get(4)==factor);assert(s->pendingAdaptive==bool(lineage));auto save=s->internalSaveState();assert(save.back()==lineage);assert(e->dispatcher(e,effSetChunk,0,save.size(),save.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==factor);++trips;}
 for(int p=0;p<s->numPrograms();++p){s->set(0,-11.5f);e->dispatcher(e,effSetProgram,0,p,nullptr,0);s->reset();assert(s->get(0)==-11.5f);assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==0);++presets;}}
 // Valid legacy chunk through an alternate restore path is a sensitive wrong-lineage control.
 assert(e->dispatcher(e,effSetChunk,0,fresh.size(),fresh.data(),0));s->reset();assert(s->adaptiveGraph);
 assert(s->internalLoadState(old.data(),old.size()));s->reset();bool wrong=s->adaptiveGraph;assert(wrong);
 assert(e->dispatcher(e,effSetChunk,0,old.size(),old.data(),0));s->reset();assert(!s->adaptiveGraph);
 e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"parameter_ids\":17,\"latency_frames\":32,\"roundtrips\":"<<trips<<",\"factory_trim_checks\":"<<presets<<",\"wrong_lineage_negative_detected\":"<<wrong<<"}\n";
}
