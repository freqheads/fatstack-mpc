// Fatstack ABI recipe; clocks supplied by DSP Lab, host adapter reused unchanged.
#define main unusedHostEntry086
#include "../../../adaptive-oversampling/host.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==8,"library block policy frames timed output.f32 trace.json");
 const int block=std::stoi(argv[2]), policy=std::stoi(argv[3]), frames=std::stoi(argv[4]);
 const bool timed=std::stoi(argv[5]);require(frames>36000&&block>0,"dimensions");
 std::vector<float> input(frames*2),output(frames*2);std::cin.read((char*)input.data(),input.size()*4);require(std::cin.gcount()==std::streamsize(input.size()*4),"short input");
 FatstackRun run(argv[1],48000,block,30,20,-6,policy,false);
 std::uint64_t callbacks=0,eventCount=0,samples=0;std::uint64_t schedule=1469598103934665603ULL;
 auto clip=[&]{for(int cursor=0;cursor<frames;){
  if(cursor==0||cursor==36000){run.fat=cursor?90:30;run.color=cursor?95:20;run.gain=cursor?12:-6;run.controls();++eventCount; schedule=(schedule^std::uint64_t(samples))*1099511628211ULL;}
  int n=std::min(block,frames-cursor);if(cursor<36000)n=std::min(n,36000-cursor);
  run.process(input,cursor,n,output.data()+2*cursor);cursor+=n;samples+=n;++callbacks;
 }};
 for(int i=0;i<3;++i)clip();const auto warmCallbacks=callbacks,warmSamples=samples;
 dsp_lab::benchmark::BatchTiming t{};if(timed)t=dsp_lab::benchmark::measure_batch(clip,0,1);else clip();
 for(float v:output)require(std::isfinite(v),"nonfinite");
 std::ofstream out(argv[6],std::ios::binary);out.write((char*)output.data(),output.size()*4);
 std::ofstream trace(argv[7]);trace<<std::setprecision(17)<<"{\"warm_samples\":"<<warmSamples<<",\"warm_callbacks\":"<<warmCallbacks<<",\"measured_samples\":"<<samples-warmSamples<<",\"measured_callbacks\":"<<callbacks-warmCallbacks<<",\"events_total\":"<<eventCount<<",\"event_schedule_hash\":\""<<schedule<<"\",\"timings_run\":"<<(timed?"true":"false")<<",\"wall_seconds\":"<<t.wallSeconds<<",\"cpu_seconds\":"<<t.cpuSeconds<<"}\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
