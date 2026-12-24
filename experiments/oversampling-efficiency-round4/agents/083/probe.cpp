#include "/private/tmp/fatstack-r4-083/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
#include <set>
int main(){
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,128);
 const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 assert(e->numParams==17&&e->initialDelay==32);for(int i=0;i<17;++i)assert(s->param(i).id==ids[i]);
 e->setParameter(e,4,1.f/3);assert(s->get(4)==1);assert(std::abs(e->getParameter(e,4)-1.f/3)<1e-7);
 s->set(0,-11.5f);auto adaptive=s->internalSaveState();auto legacy=adaptive;legacy.resize(legacy.size()-6);for(size_t i=legacy.size()-4;i<legacy.size();++i)legacy[i]=0;
 std::uint64_t integratedFrames[2]={}; int trips=0;for(int lineage=0;lineage<2;++lineage){auto chunk=lineage?adaptive:legacy;
 assert(e->dispatcher(e,effSetChunk,0,chunk.size(),chunk.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==1&&s->get(0)==-11.5f);
 auto saved=s->internalSaveState();assert(saved.back()==lineage);assert(e->dispatcher(e,effSetChunk,0,saved.size(),saved.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));
 float l[128],r[128],ol[128],orr[128];const float* input[]={l,r};float* output[]={ol,orr};mpc::ProcessContext ctx;ctx.inputs=input;ctx.outputs=output;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=128;
 for(int block=0;block<110;++block){for(int n=0;n<128;++n){l[n]=(block==1?4.f:.001f);r[n]=-l[n];}s->process(ctx);if(lineage)assert(s->routeWithinCeiling());}
 std::uint64_t c[7];s->copyIslandCounters(c);for(int j=0;j<4;++j)integratedFrames[lineage]+=c[j];assert(lineage?integratedFrames[lineage]>0:integratedFrames[lineage]==0);
 ++trips;}
 // Sensitive negative: direct SDK loading cannot stage absent metadata.
 assert(e->dispatcher(e,effSetChunk,0,adaptive.size(),adaptive.data(),0));s->reset();
 assert(s->internalLoadState(legacy.data(),legacy.size()));s->reset();assert(s->adaptiveGraph);bool wrongLineage=true;
 assert(e->dispatcher(e,effSetChunk,0,legacy.size(),legacy.data(),0));s->reset();assert(!s->adaptiveGraph);
 // A fresh parameter-only restore of the identical factor carries no lineage.
 FatstackSkin parameterOnly;parameterOnly.prepare(48000,128);parameterOnly.setNormalised(4,1.f/3);parameterOnly.reset();assert(parameterOnly.adaptiveGraph&&parameterOnly.get(4)==1);
 std::uint64_t checks=0,total[7]={};std::set<int> routes;
 for(double rate:{8000.,44100.,48000.,96000.,192000.}){
 FatstackLimiterIsland island;island.prepare(128,rate);island.reset(1);
 for(int n=0;n<int(rate*.25)+900;++n){double a=(n==90?4.:.001),b=-a,g=1;float k=.9f,z=0;
 island.begin(1);island.capture(&a,&b,&k,&z,&z,&g,true,false,1);
 int route=island.currentRoute();routes.insert(route);assert(route==1||route==4);assert(island.routeWithinCeiling());++checks;
 }
 std::uint64_t c[7];island.counters(c);assert(c[0]==0&&c[2]==0&&c[3]==0&&c[1]>0&&c[6]>0);for(int j=0;j<7;++j)total[j]+=c[j];
 // Warm high-factor state must be discarded immediately on selected2 drop.
 island.reset(3);island.begin(1);assert(island.currentRoute()==1&&island.routeWithinCeiling());++checks;
 }
 e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\"lineage_roundtrips\":"<<trips<<",\"integrated_counter_frames\":["<<integratedFrames[0]<<","<<integratedFrames[1]<<"],\"wrong_lineage_negative_reproduced\":"<<wrongLineage<<",\"route_checks\":"<<checks<<",\"routes\":[";bool first=true;for(int v:routes){if(!first)std::cout<<",";first=false;std::cout<<v;}std::cout<<"],\"counter_frames\":[";for(int j=0;j<4;++j){if(j)std::cout<<",";std::cout<<total[j];}std::cout<<"],\"switches\":"<<total[4]<<",\"replay_frames\":"<<total[5]<<",\"safety_upshifts\":"<<total[6]<<",\"parameter_count\":17,\"reported_latency\":32,\"normalized_selected2\":"<<(1.f/3)<<"}\n";
}
