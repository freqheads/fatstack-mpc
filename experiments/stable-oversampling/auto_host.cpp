// Extend the existing Fatstack ABI adapter with actual island-mode diagnostics.
#define main unusedAdaptiveHostEntry
#include "../adaptive-oversampling/host.cpp"
#undef main
#include <fstream>
static void actual(FatstackRun& run,std::ostream& s){
 using Get=void(*)(AEffect*,std::uint64_t*);auto get=reinterpret_cast<Get>(dlsym(run.lib,"FatstackIslandCounters"));
 if(!get){s<<"\"actual_mode_frames\":null";return;}std::array<std::uint64_t,7> values{};get(run.e,values.data());
 s<<"\"actual_mode_frames\":["<<values[0]<<','<<values[1]<<','<<values[2]<<','<<values[3]<<"],\"actual_switches\":"<<values[4]<<",\"replayed_frames\":"<<values[5]<<",\"safety_upshifts\":"<<values[6];
}
int main(int argc,char**argv){try{
 require(argc==12||argc==13,"Expected standard study arguments and optional trace");
 const std::string task=argv[1];const int rate=std::stoi(argv[3]),block=std::stoi(argv[4]),policy=std::stoi(argv[8]),events=std::stoi(argv[9]),frames=std::stoi(argv[10]),iterations=std::stoi(argv[11]);
 require(rate>=8000&&block>=1&&block<=4096&&frames>=1024,"Invalid study case");
 std::vector<float> input(std::size_t(frames)*2),output(std::size_t(frames)*2);
 std::cin.read(reinterpret_cast<char*>(input.data()),std::streamsize(input.size()*sizeof(float)));require(std::cin.gcount()==std::streamsize(input.size()*sizeof(float)),"Short input");
 FatstackRun run(argv[2],rate,block,std::stof(argv[5]),std::stof(argv[6]),std::stof(argv[7]),policy,events);
 if(task=="render"){
  for(int cursor=0;cursor<frames;){int n=std::min(block,frames-cursor);if(events&&cursor<rate*3/4)n=std::min(n,rate*3/4-cursor);run.process(input,cursor,n,output.data()+2*cursor);cursor+=n;}
  for(float v:output)require(std::isfinite(v),"Nonfinite output");std::cout.write(reinterpret_cast<char*>(output.data()),std::streamsize(output.size()*sizeof(float)));
  if(argc==13){std::ofstream trace(argv[12]);trace<<std::setprecision(17)<<'{';run.info(trace);trace<<',';actual(run,trace);trace<<"}\n";}
 }else{
  require(task=="benchmark"&&!events&&iterations>0,"Invalid CPU workload");std::size_t cursor=0;
  const auto operation=[&]{int n=std::min(std::size_t(block),std::size_t(frames)-cursor);run.process(input,cursor,n,nullptr);cursor+=n;if(cursor==std::size_t(frames))cursor=0;};
  for(int i=0;i<(frames+block-1)/block*3;++i)operation();
  const auto timing=dsp_lab::benchmark::measure_batch(operation,64,std::size_t(iterations));double checksum=0;
  for(int c=2;c<4;++c)for(float v:run.audio[c]){require(std::isfinite(v),"Nonfinite output");checksum+=v;}
  std::cout<<std::setprecision(17)<<"{\"wall_seconds\":"<<timing.wallSeconds<<",\"cpu_seconds\":"<<timing.cpuSeconds<<",\"iterations\":"<<timing.iterations<<",\"warmup_iterations\":"<<timing.warmupIterations<<",\"checksum\":"<<checksum<<',';actual(run,std::cout);std::cout<<"}\n";
 }
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
