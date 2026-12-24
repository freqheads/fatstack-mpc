// Fatstack 1.3-specific ABI/policy experiment. No production source is changed.
#include "mpc_vst2_abi.h"
#include <dsp_lab/runtime_fft.hpp>
#include <dsp_lab/benchmark.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstdint>
#include <dlfcn.h>
#include <iostream>
#include <iomanip>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

static void require(bool b,const char* s){if(!b)throw std::runtime_error(s);}
static VstIntPtr callback(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
struct FatstackRun {
 void* lib=nullptr; AEffect* e=nullptr;
 int rate,block,policy,mode,pending=-1,lowerFrames=0,seen=0,write=0,hop=0,switches=0;
 float fat,color,gain; double highRatio=0,maxHighRatio=0; bool events,eventDone=false;
 std::array<std::array<float,256>,2> history{};
 std::array<float,256> window{};
 dsp_lab::runtime::Radix2FFT<256,float> fft;
 std::array<std::vector<float>,4> audio;
 std::array<std::uint64_t,4> modeFrames{};
 FatstackRun(const char* path,int r,int b,float f,float c,float g,int p,bool ev):rate(r),block(b),policy(p),mode(p<=3?p:p==4?(c<35?1:c<70?2:3):p==8?2:3),fat(f),color(c),gain(g),events(ev) {
  lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!lib)throw std::runtime_error(dlerror());
  auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));require(entry,"Missing entry");
  e=entry(callback);require(e&&e->numParams==17&&e->numPrograms==7,"Wrong Fatstack schema");
  e->dispatcher(e,effOpen,0,0,nullptr,0);e->dispatcher(e,effOpen,0,0,nullptr,0);
  e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
  controls();e->setParameter(e,4,float(mode)/3);e->setParameter(e,5,0);e->setParameter(e,6,1);
  e->dispatcher(e,effMainsChanged,0,1,nullptr,0);require(e->initialDelay==32,"Unexpected latency");
  for(auto& a:audio)a.resize(block);
  for(int n=0;n<256;++n)window[n]=float(.5-.5*std::cos(6.283185307179586*n/255));
 }
 ~FatstackRun(){if(e){e->dispatcher(e,effMainsChanged,0,0,nullptr,0);e->dispatcher(e,effClose,0,0,nullptr,0);}if(lib)dlclose(lib);}
 void controls(){e->setParameter(e,1,fat/100);e->setParameter(e,2,color/100);e->setParameter(e,3,(gain+36)/72);}
 void select(int desired){if(desired!=mode){mode=desired;++switches;e->setParameter(e,4,float(mode)/3);}}
 void inspect(int n){
  for(int i=0;i<n;++i){for(int c=0;c<2;++c)history[c][write]=audio[c][i];write=(write+1)&255;++seen;
   if(++hop<128)continue;hop=0;if(seen<256)continue;
   highRatio=0;
   for(int c=0;c<2;++c){std::array<std::complex<float>,256> bins{};for(int j=0;j<256;++j)bins[j]=history[c][(write+j)&255]*window[j];fft.run(bins);
    double total=0,hi=0;for(int k=1;k<=128;++k){const double power=std::norm(bins[k]);total+=power;if(double(k)*rate/256>=8000)hi+=power;}
    highRatio=std::max(highRatio,total>1e-24?hi/total:0.);
   }
   maxHighRatio=std::max(maxHighRatio,highRatio);
  }
 }
 int process(const std::vector<float>& input,std::size_t cursor,int count,float* interleaved){
  if(events&&!eventDone&&cursor>=std::size_t(rate*3/4)){fat=90;color=95;gain=12;controls();eventDone=true;}
  double peak=0;for(int i=0;i<count;++i)for(int c=0;c<2;++c){audio[c][i]=input[2*(cursor+i)+c];peak=std::max(peak,std::abs(double(audio[c][i])));}
  if(policy==5||policy==6){inspect(count);int requested=highRatio>.15?3:highRatio>.01?2:1;
   if(policy==6){const double driven=peak*std::pow(10.,gain/20.);if(driven>.5&&fat>=50)requested=3;else if(color>=70||(driven>.25&&fat>=30))requested=std::max(requested,2);}
   if(requested>mode){select(requested);pending=-1;lowerFrames=0;}
   else if(requested<mode){if(pending!=requested){pending=requested;lowerFrames=0;}lowerFrames+=count;if(lowerFrames>=rate/4){select(requested);pending=-1;lowerFrames=0;}}
   else {pending=-1;lowerFrames=0;}
  }
  if(policy==7&&cursor>=std::size_t(rate*3/4))select(2);
  if(policy==8&&cursor>=std::size_t(rate*3/4))select(3);
  if(policy==4)select(color<35?1:color<70?2:3);
  float* in[]{audio[0].data(),audio[1].data()};float* out[]{audio[2].data(),audio[3].data()};
  e->processReplacing(e,in,out,count);modeFrames[mode]+=count;
  if(interleaved)for(int i=0;i<count;++i)for(int c=0;c<2;++c)interleaved[2*i+c]=audio[c+2][i];
  return count;
 }
 void info(std::ostream& s)const{s<<"\"switches\":"<<switches<<",\"max_input_hf_power_ratio\":"<<maxHighRatio<<",\"mode_frames\":[";for(int i=0;i<4;++i){if(i)s<<',';s<<modeFrames[i];}s<<']';}
};
int main(int argc,char** argv){try{
 require(argc==12||argc==13,"Expected render|benchmark plugin rate block fat color gain policy events frames iterations");
 const std::string task=argv[1];const int rate=std::stoi(argv[3]),block=std::stoi(argv[4]),policy=std::stoi(argv[8]),events=std::stoi(argv[9]),frames=std::stoi(argv[10]),iterations=std::stoi(argv[11]);
 require(rate>=8000&&block>=1&&block<=4096&&frames>=1024&&policy>=0&&policy<=8,"Invalid study configuration");
 std::vector<float> input(std::size_t(frames)*2),output(std::size_t(frames)*2);
 std::cin.read(reinterpret_cast<char*>(input.data()),std::streamsize(input.size()*sizeof(float)));require(std::cin.gcount()==std::streamsize(input.size()*sizeof(float)),"Short input");
 for(float v:input)require(std::isfinite(v),"Nonfinite source");
 FatstackRun run(argv[2],rate,block,std::stof(argv[5]),std::stof(argv[6]),std::stof(argv[7]),policy,events);
 std::cout<<std::setprecision(17);std::cerr<<std::setprecision(17);
 if(task=="render"){
  for(int cursor=0;cursor<frames;){int n=std::min(block,frames-cursor);if(events&&cursor<rate*3/4)n=std::min(n,rate*3/4-cursor);run.process(input,cursor,n,output.data()+2*cursor);cursor+=n;}
  for(float v:output)require(std::isfinite(v),"Nonfinite output");
  std::cout.write(reinterpret_cast<const char*>(output.data()),std::streamsize(output.size()*sizeof(float)));
  if(argc==13){std::ofstream trace(argv[12]);trace<<std::setprecision(17)<<'{';run.info(trace);trace<<"}\n";}
 }else{
  require(task=="benchmark"&&iterations>0&&!events,"Invalid benchmark");std::size_t cursor=0;
  const auto operation=[&]{int n=std::min(std::size_t(block),std::size_t(frames)-cursor);run.process(input,cursor,n,nullptr);cursor+=n;if(cursor==std::size_t(frames))cursor=0;};
  // Warm the policy and nonlinear state through the complete clip before timing.
  for(int i=0;i<(frames+block-1)/block*3;++i)operation();
  const auto t=dsp_lab::benchmark::measure_batch(operation,64,std::size_t(iterations));double checksum=0;
  for(int c=2;c<4;++c)for(float v:run.audio[c]){require(std::isfinite(v),"Nonfinite benchmark output");checksum+=v;}
  std::cout<<"{\"wall_seconds\":"<<t.wallSeconds<<",\"cpu_seconds\":"<<t.cpuSeconds<<",\"iterations\":"<<t.iterations<<",\"warmup_iterations\":"<<t.warmupIterations<<",\"checksum\":"<<checksum<<",\"cpu_clock\":\""<<dsp_lab::benchmark::process_cpu_clock_name()<<"\",";run.info(std::cout);std::cout<<"}\n";
 }
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
