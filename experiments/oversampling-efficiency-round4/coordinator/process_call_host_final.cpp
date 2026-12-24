// Supplemental Fatstack-only VST2 process-call boundary. Historical host remains primary.
#define main fatstack_historical_main
#include "../../adaptive-oversampling/host.cpp"
#undef main
#include <cstring>
struct PreparedBlock {
 std::array<std::vector<float>,2> in;int count;
 PreparedBlock(const std::vector<float>& source,int cursor,int n,int capacity):count(n){
  for(auto& channel:in)channel.resize(capacity);
  for(int c=0;c<2;++c){require(reinterpret_cast<std::uintptr_t>(in[c].data())%16==0,"Unaligned prepared input");for(int i=0;i<n;++i)in[c][i]=source[2*(cursor+i)+c];}
 }
};
int main(int argc,char** argv){try{
 require(argc==12||argc==13,"Expected render|benchmark plugin rate block fat color gain policy events frames iterations");
 const std::string task=argv[1];const int rate=std::stoi(argv[3]),block=std::stoi(argv[4]),policy=std::stoi(argv[8]),events=std::stoi(argv[9]),frames=std::stoi(argv[10]),iterations=std::stoi(argv[11]);
 require(rate>=8000&&block>=1&&block<=4096&&frames>=1024&&policy>=0&&policy<=3&&!events,"Fixed policies0-3 only; no events");
 std::vector<float> input(std::size_t(frames)*2),output(std::size_t(frames)*2);
 std::cin.read(reinterpret_cast<char*>(input.data()),std::streamsize(input.size()*sizeof(float)));require(std::cin.gcount()==std::streamsize(input.size()*sizeof(float)),"Short input");for(float v:input)require(std::isfinite(v),"Nonfinite source");
 const auto original=input;
 FatstackRun run(argv[2],rate,block,std::stof(argv[5]),std::stof(argv[6]),std::stof(argv[7]),policy,false);
 require(std::abs(run.e->getParameter(run.e,4)-float(policy)/3)<1e-6,"Policy readback");
 for(int c=0;c<4;++c)require(reinterpret_cast<std::uintptr_t>(run.audio[c].data())%16==0,"Historical input alignment changed");
 std::vector<PreparedBlock> blocks;blocks.reserve((frames+block-1)/block);
 for(int cursor=0;cursor<frames;cursor+=block)blocks.emplace_back(input,cursor,std::min(block,frames-cursor),block);
 std::size_t cursor=0;
 const auto operation=[&]{auto& b=blocks[cursor];float* in[]{b.in[0].data(),b.in[1].data()};float* out[]{run.audio[2].data(),run.audio[3].data()};run.e->processReplacing(run.e,in,out,b.count);if(++cursor==blocks.size())cursor=0;};
 std::cout<<std::setprecision(17);
 if(task=="verify"){
  require(iterations>0,"Positive verify iterations");
#ifdef FATSTACK_VERIFY_CORRUPT_PREPARED
  blocks.front().in[0][0]+=1.f;
#endif
#ifdef FATSTACK_VERIFY_IGNORE_PARTIAL
  blocks.back().count=block;
#endif
  FatstackRun reference(argv[2],rate,block,std::stof(argv[5]),std::stof(argv[6]),std::stof(argv[7]),policy,false);
  std::size_t rawCursor=0,framesChecked=0,wraps=0;
  const std::size_t calls=blocks.size()*3+64+std::size_t(iterations);
  for(std::size_t call=0;call<calls;++call){
   auto& prepared=blocks[cursor];const int n=prepared.count;
   require(n==int(std::min(std::size_t(block),std::size_t(frames)-rawCursor)),"Partial-block schedule mismatch");
   reference.process(input,rawCursor,n,nullptr);operation();
   for(int c=0;c<2;++c){
    require(std::memcmp(run.audio[c+2].data(),reference.audio[c+2].data(),std::size_t(n)*sizeof(float))==0,"Wrapped output mismatch");
    for(int i=0;i<n;++i){require(std::isfinite(run.audio[c+2][i]),"Nonfinite wrapped output");require(std::memcmp(&prepared.in[c][i],&original[2*(rawCursor+i)+c],sizeof(float))==0,"Prepared input mutated");}
   }
   framesChecked+=n;rawCursor+=n;if(rawCursor==std::size_t(frames)){rawCursor=0;++wraps;}
  }
  require(cursor==((calls)%blocks.size()),"Wrapped block cursor mismatch");
  std::cout<<"{\"verified\":true,\"callbacks\":"<<calls<<",\"frames\":"<<framesChecked<<",\"wraps\":"<<wraps<<",\"partial_frames\":"<<(frames%block)<<",\"warmup_callbacks\":64,\"prewarm_clips\":3,\"timing_performed\":false}\n";
 }else if(task=="render"){
  int offset=0;for(const auto& b:blocks){operation();for(int i=0;i<b.count;++i)for(int c=0;c<2;++c)output[2*(offset+i)+c]=run.audio[c+2][i];offset+=b.count;}
  for(float v:output)require(std::isfinite(v),"Nonfinite output");
  for(int start=0,j=0;start<frames;start+=block,++j)for(int i=0;i<blocks[j].count;++i)for(int c=0;c<2;++c)require(std::memcmp(&blocks[j].in[c][i],&original[2*(start+i)+c],4)==0,"Input mutated");
  std::cout.write(reinterpret_cast<const char*>(output.data()),std::streamsize(output.size()*sizeof(float)));
  if(argc==13){std::ofstream trace(argv[12]);trace<<"{\"scope\":\"supplemental fixed-policy render\",\"mode_frames\":[";for(int i=0;i<4;++i){if(i)trace<<",";trace<<(i==policy?frames:0);}trace<<"]}\n";}
 }else{
  require(task=="benchmark"&&iterations>0,"Invalid benchmark");for(std::size_t i=0;i<blocks.size()*3;++i)operation();
  const auto t=dsp_lab::benchmark::measure_batch(operation,64,std::size_t(iterations));
  double checksum=0;for(int c=2;c<4;++c)for(float v:run.audio[c]){require(std::isfinite(v),"Nonfinite output");checksum+=v;}
  for(int start=0,j=0;start<frames;start+=block,++j)for(int i=0;i<blocks[j].count;++i)for(int c=0;c<2;++c)require(std::memcmp(&blocks[j].in[c][i],&original[2*(start+i)+c],4)==0,"Input mutated");
  std::cout<<"{\"wall_seconds\":"<<t.wallSeconds<<",\"cpu_seconds\":"<<t.cpuSeconds<<",\"iterations\":"<<t.iterations<<",\"warmup_iterations\":"<<t.warmupIterations<<",\"checksum\":"<<checksum<<",\"cpu_clock\":\""<<dsp_lab::benchmark::process_cpu_clock_name()<<"\",\"scope\":\"prepacked process call plus block cursor; no input packing/peak scan/mode accounting; no subtraction\"}\n";
 }
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
