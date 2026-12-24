// Cold aligned counterfactual: cursor advances, plugin does not process warmup.
// Fatstack-specific raw callback instrumentation; generic timing stays DSP Lab.
#define main unusedHostEntry081
#include "/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/adaptive-oversampling/host.cpp"
#undef main
struct Row081 {int cursor,n;dsp_lab::benchmark::BatchTiming t;std::array<std::uint64_t,7> before{},after{};};
int main(int argc,char**argv){try{
 require(argc==14,"plugin rate block fat color gain policy frames iterations raw.jsonl output.f32 timed(0|1) trace.json");
 int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),frames=std::stoi(argv[8]),iterations=std::stoi(argv[9]);bool timed=std::stoi(argv[12]);
 require(rate>=8000&&block>0&&block<=4096&&frames>=1024&&iterations>0,"Invalid dimensions");
 std::vector<float> input(std::size_t(frames)*2);std::cin.read((char*)input.data(),input.size()*4);require(std::cin.gcount()==std::streamsize(input.size()*4),"Short input");
 FatstackRun run(argv[1],rate,block,std::stof(argv[4]),std::stof(argv[5]),std::stof(argv[6]),std::stoi(argv[7]),false);
 using Get=void(*)(AEffect*,std::uint64_t*);auto get=reinterpret_cast<Get>(dlsym(run.lib,"FatstackIslandCounters"));const bool hasCounters=get!=nullptr;
 int cursor=0;auto operation=[&]{int n=std::min(block,frames-cursor);run.process(input,cursor,n,nullptr);cursor+=n;if(cursor==frames)cursor=0;};
 int clips=(frames+block-1)/block;for(int i=0;i<3*clips+64;++i){cursor+=std::min(block,frames-cursor);if(cursor==frames)cursor=0;}
 std::vector<Row081> rows(iterations);std::vector<float> output;output.reserve(std::size_t(iterations)*block*2);
 std::array<std::uint64_t,7> warm{};if(get)get(run.e,warm.data());const int start=cursor;
 for(auto& row:rows){row.cursor=cursor;row.n=std::min(block,frames-cursor);if(get)get(run.e,row.before.data());
  if(timed)row.t=dsp_lab::benchmark::measure_batch(operation,0,1);else operation();
  if(get)get(run.e,row.after.data());for(int i=0;i<row.n;++i)for(int c=2;c<4;++c){float v=run.audio[c][i];require(std::isfinite(v),"Nonfinite output");output.push_back(v);}
 }
 std::ofstream raw(argv[10]);raw<<std::setprecision(17);for(std::size_t i=0;i<rows.size();++i){auto&r=rows[i];raw<<"{\"index\":"<<i<<",\"cursor\":"<<r.cursor<<",\"frames\":"<<r.n<<",\"wall_seconds\":"<<r.t.wallSeconds<<",\"cpu_seconds\":"<<r.t.cpuSeconds<<",\"switches\":"<<r.after[4]-r.before[4]<<",\"replayed_frames\":"<<r.after[5]-r.before[5]<<",\"safety_upshifts\":"<<r.after[6]-r.before[6]<<"}\n";}
 std::ofstream audio(argv[11],std::ios::binary);audio.write((char*)output.data(),output.size()*4);
 std::ofstream trace(argv[13]);trace<<"{\"counters_available\":"<<(hasCounters?"true":"false")<<",\"warm_callbacks\":"<<0<<",\"measured_start_cursor\":"<<start<<",\"measured_callbacks\":"<<iterations<<",\"output_frames\":"<<output.size()/2<<",\"warm_replayed_frames\":"<<warm[5]<<",\"timings_run\":"<<(timed?"true":"false")<<',';std::array<std::uint64_t,7> final{};if(get)get(run.e,final.data());trace<<"\"final_replayed_frames\":"<<final[5];trace<<"}\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
