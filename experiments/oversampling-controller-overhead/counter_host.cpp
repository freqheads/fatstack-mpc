// Fatstack-specific prospective controls/event schedule. Numerical capture only.
#define main fatstack_historical_main
#include "/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/adaptive-oversampling/host.cpp"
#undef main
#include "mpc_plugin.h"
int main(int argc,char**argv){try{
 const bool controlDouble=argc==9&&std::string(argv[8])=="control-double";
 require(argc==8||controlDouble,"plugin rate callback factor automation frames trace [control-double]");
 const int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),factor=std::stoi(argv[4]),events=std::stoi(argv[5]),frames=std::stoi(argv[6]);
 int policy=-1;for(int i=0;i<4;++i)if((1<<i)==factor)policy=i;
 require(rate>=8000&&block>=1&&block<=4096&&policy>=0&&(events==0||events==1)&&frames>0,"Invalid prospective configuration");
 std::vector<float>x(std::size_t(frames)*2),y(x.size());std::cin.read(reinterpret_cast<char*>(x.data()),x.size()*sizeof(float));require(std::cin.gcount()==std::streamsize(x.size()*sizeof(float)),"Short input");for(float v:x)require(std::isfinite(v),"Nonfinite prospective source");
 FatstackRun run(argv[1],rate,block,65,60,0,policy,false);run.e->setParameter(run.e,0,2.f/3.f);
 auto* sdkPlugin=controlDouble?nullptr:mpc::detail::self(run.e);
 if(!controlDouble){require(sdkPlugin&&sdkPlugin->sampleRate()==double(rate),"SDK sample-rate readback mismatch");require(sdkPlugin->maxBlockSize()==block,"SDK max-block readback mismatch");}
 const float initial[]{2.f/3.f,.65f,.6f,.5f,float(policy)/3,0,1};
 std::ofstream trace(argv[7]);trace<<std::setprecision(17)<<"{\"sdk_stored_rate\":";if(sdkPlugin)trace<<sdkPlugin->sampleRate();else trace<<"null";trace<<",\"sdk_max_block\":";if(sdkPlugin)trace<<sdkPlugin->maxBlockSize();else trace<<"null";trace<<",\"normalized_initial\":[";
 for(int p=0;p<7;++p){const float q=run.e->getParameter(run.e,p);require(std::isfinite(q)&&std::abs(q-initial[p])<1e-6,"Initial readback mismatch");if(p)trace<<',';trace<<q;}trace<<"],\"latency\":"<<run.e->initialDelay<<",\"events\":[";
 const int times[]{0,37,1023,8191,14349};const float colors[]{0,100,0,100,60};int event=0,pos=0,callbacks=0,minimum=block,maximum=0;bool comma=false;
 while(pos<frames){
  if(events&&event<5&&pos==times[event]){const float target=colors[event]/100;run.e->setParameter(run.e,2,target);const float read=run.e->getParameter(run.e,2);require(std::isfinite(read)&&std::abs(read-target)<1e-6,"Event readback mismatch");if(comma)trace<<',';comma=true;trace<<"{\"sample\":"<<pos<<",\"Color\":"<<read*100<<'}';++event;}
  int n=std::min(block-pos%block,frames-pos);if(events&&event<5)n=std::min(n,times[event]-pos);require(n>0,"Event order");
  for(int c=0;c<2;++c)for(int i=0;i<n;++i)run.audio[c][i]=x[2*(pos+i)+c];
  float* in[]{run.audio[0].data(),run.audio[1].data()};float* out[]{run.audio[2].data(),run.audio[3].data()};run.e->processReplacing(run.e,in,out,n);
  for(int c=0;c<2;++c)for(int i=0;i<n;++i){const float value=run.audio[c+2][i];require(std::isfinite(value),"Nonfinite prospective output");y[2*(pos+i)+c]=value;}
  ++callbacks;minimum=std::min(minimum,n);maximum=std::max(maximum,n);pos+=n;
 }
 trace<<"],\"frames\":"<<pos<<",\"callbacks\":"<<callbacks<<",\"minimum_callback\":"<<minimum<<",\"maximum_callback\":"<<maximum<<",\"island_counters\":[";using Counts=void(*)(AEffect*,std::uint64_t*);auto counts=reinterpret_cast<Counts>(dlsym(run.lib,"FatstackIslandCounters"));require(counts,"Missing island counters");std::uint64_t values[7]{};counts(run.e,values);for(int i=0;i<7;++i){if(i)trace<<',';trace<<values[i];}trace<<"]}\n";
 std::cout.write(reinterpret_cast<const char*>(y.data()),y.size()*sizeof(float));
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
