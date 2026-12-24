// Fatstack-specific live factor/lifecycle schedule, no timing.
#define main fatstack_historical_main
#include "../../adaptive-oversampling/host.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==6,"plugin rate callback frames trace");const int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),frames=std::stoi(argv[4]);require(rate>=8000&&block>0&&block<=4096&&frames>0,"bounds");
 std::vector<float>x(std::size_t(frames)*2),y(x.size());std::cin.read(reinterpret_cast<char*>(x.data()),x.size()*sizeof(float));require(std::cin.gcount()==std::streamsize(x.size()*sizeof(float)),"short input");
 FatstackRun run(argv[1],rate,block,67,78,6,0,false);run.e->setParameter(run.e,0,.5f); // physical Output=0dB anchor
 const int times[]{0,97,1023,4097,8191,12001,16003,20011,24001,28001};
 const int factors[]{0,3,0,2,1,3,0,2,3,0};
 int event=0,pos=0;std::ofstream trace(argv[5]);trace<<"{\"events\":[";bool comma=false;
 while(pos<frames){
  if(event<10&&pos==times[event]){
   run.select(factors[event]);require(std::abs(run.e->getParameter(run.e,4)-float(factors[event])/3)<1e-6,"factor readback");
   if(event==4)run.e->dispatcher(run.e,effSetSampleRate,0,0,nullptr,44100);
   if(event==5){run.e->dispatcher(run.e,effMainsChanged,0,0,nullptr,0);run.e->dispatcher(run.e,effMainsChanged,0,1,nullptr,0);}
   if(event==6)run.e->dispatcher(run.e,effSetSampleRate,0,0,nullptr,96000);
   if(event==7){run.e->setParameter(run.e,2,.07f);run.e->setParameter(run.e,0,.7f);}
   if(event==8)run.e->dispatcher(run.e,effSetSampleRate,0,0,nullptr,8000);
   if(event==9){run.e->dispatcher(run.e,effSetSampleRate,0,0,nullptr,float(rate));run.e->setParameter(run.e,0,.5f);}
   if(comma)trace<<',';comma=true;trace<<"{\"sample\":"<<pos<<",\"factor\":"<<(1<<factors[event])<<",\"reported_latency\":"<<run.e->initialDelay<<'}';require(run.e->initialDelay==32,"latency");++event;
  }
  int n=std::min(block,frames-pos);if(event<10)n=std::min(n,times[event]-pos);require(n>0,"schedule");
  for(int c=0;c<2;++c)for(int i=0;i<n;++i)run.audio[c][i]=x[2*(pos+i)+c];
  float* in[]{run.audio[0].data(),run.audio[1].data()};float* out[]{run.audio[2].data(),run.audio[3].data()};run.e->processReplacing(run.e,in,out,n);
  for(int c=0;c<2;++c)for(int i=0;i<n;++i)y[2*(pos+i)+c]=run.audio[c+2][i];pos+=n;
 }
 trace<<"],\"frames\":"<<frames<<"}\n";std::cout.write(reinterpret_cast<const char*>(y.data()),y.size()*sizeof(float));
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
