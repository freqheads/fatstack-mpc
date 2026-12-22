#include "mpc_vst2_abi.h"
#include <dsp_lab/benchmark.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <dlfcn.h>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#if defined(__linux__)
#include <unistd.h>
#endif

static void require(bool value,const char* msg){if(!value)throw std::runtime_error(msg);}
static VstIntPtr callback(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
struct Library {
    void* handle=nullptr;
    using Entry=AEffect*(*)(audioMasterCallback);
    Entry entry=nullptr;
    using Bytes=std::size_t(*)(AEffect*);
    Bytes bytes=nullptr;
    explicit Library(const char* path) {
        handle=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!handle)throw std::runtime_error(dlerror());
        entry=reinterpret_cast<Entry>(dlsym(handle,"VSTPluginMain"));require(entry,"Missing entry");
        bytes=reinterpret_cast<Bytes>(dlsym(handle,"FatstackFIRStorageBytes"));
    }
    ~Library(){if(handle)dlclose(handle);}
};
struct Plugin {
    Library& library;AEffect* e=nullptr;
    Plugin(Library& lib,int rate,int block,int mode):library(lib) {
        e=lib.entry(callback);require(e,"No plugin");
        require(e->numParams==17 && e->numPrograms==7,"Schema changed");
        e->dispatcher(e,effOpen,0,0,nullptr,0);e->dispatcher(e,effOpen,0,0,nullptr,0);
        e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));
        e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
        e->setParameter(e,1,.55f);e->setParameter(e,2,.48f);e->setParameter(e,3,.5f);
        e->setParameter(e,4,float(mode)/3);e->setParameter(e,5,0);e->setParameter(e,6,1);
        e->dispatcher(e,effMainsChanged,0,1,nullptr,0);
        require(e->initialDelay==32,"Latency changed");
    }
    ~Plugin(){if(e){e->dispatcher(e,effMainsChanged,0,0,nullptr,0);e->dispatcher(e,effClose,0,0,nullptr,0);}}
    std::size_t bytes(){return library.bytes?library.bytes(e):0;}
};
static std::uint32_t bits(float value){std::uint32_t r;std::memcpy(&r,&value,sizeof r);return r;}
struct Errors {
    std::uint64_t words=0,unequal=0;double maximum=0;long double squared=0;
    void add(float a,float b){
        require(std::isfinite(a)&&std::isfinite(b),"Nonfinite plugin output");
        ++words;unequal+=bits(a)!=bits(b);const double d=double(a)-double(b);
        maximum=std::max(maximum,std::abs(d));squared+=static_cast<long double>(d)*d;
    }
};
static void printErrors(const Errors& e){std::cout<<"{\"words\":"<<e.words<<",\"unequal\":"<<e.unequal<<",\"max_abs\":"<<e.maximum<<",\"rms_error\":"<<(e.words?std::sqrt(double(e.squared/e.words)):0)<<'}';}
static void compare(const std::array<std::unique_ptr<Library>,4>& libs) {
    std::array<Errors,3> total{};int cases=0;std::size_t maximumScratch=0;
    std::cout<<"{\"cases\":[";
    for(int rate:{8000,44100,48000,96000,192000})for(int block:{1,37,128,511})for(int mode=0;mode<4;++mode)for(bool dynamic:{false,true}) {
        constexpr int frames=12288;
        std::array<std::vector<float>,2> input;
        std::uint32_t seed=1977u^unsigned(rate)^unsigned(block)^unsigned(mode*87)^unsigned(dynamic);
        for(auto& channel:input) {
            channel.resize(frames);
            for(int n=0;n<frames;++n){seed=seed*1664525u+1013904223u;channel[n]=float((double(seed)/4294967296.*2.-1.)*.9);if(n<73 || n>=11000)channel[n]=0;}
        }
        if(block==37)input[0][79]=std::numeric_limits<float>::quiet_NaN();
        std::array<std::unique_ptr<Plugin>,4> plugins;
        for(int j=0;j<4;++j)plugins[j]=std::make_unique<Plugin>(*libs[j],rate,block,mode);
        std::array<std::array<std::vector<float>,2>,4> output;
        for(auto& channels:output)for(auto& channel:channels)channel.resize(1024);
        std::array<Errors,3> errors{};
        const std::array<int,8> boundaries{{997,2023,4096,6143,8192,10003,11000,frames}};
        std::size_t edge=0;
        for(int cursor=0;cursor<frames;) {
            for(auto& plugin:plugins) {
                auto* e=plugin->e;
                if(cursor==997){e->setParameter(e,1,.8f);e->setParameter(e,2,.9f);e->setParameter(e,3,.65f);}
                if(cursor==2023){e->dispatcher(e,effSetProgram,0,2,nullptr,0);e->setParameter(e,4,float(mode)/3);}
                if(cursor==4096){e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->setParameter(e,5,1);e->setParameter(e,6,.7f);}
                if(cursor==6143 && dynamic)e->setParameter(e,4,float((mode+1)%4)/3);
                if(cursor==8192)e->dispatcher(e,effSetBlockSize,0,1024,nullptr,0);
                if(cursor==10003){e->dispatcher(e,effMainsChanged,0,0,nullptr,0);e->dispatcher(e,effMainsChanged,0,1,nullptr,0);}
            }
            while(boundaries[edge]<=cursor)++edge;
            const int count=std::min(cursor>=8192?1024:block,boundaries[edge]-cursor);
            for(int j=0;j<4;++j) {
                float* out[]{output[j][0].data(),output[j][1].data()};
                float* in[]{input[0].data()+cursor,input[1].data()+cursor};
                if(block==37 && mode==2){for(int c=0;c<2;++c)std::copy_n(in[c],count,out[c]);in[0]=out[0];in[1]=out[1];}
                plugins[j]->e->processReplacing(plugins[j]->e,in,out,count);
            }
            for(int j=0;j<3;++j)for(int c=0;c<2;++c)for(int n=0;n<count;++n){
                errors[j].add(output[0][c][n],output[j+1][c][n]);total[j].add(output[0][c][n],output[j+1][c][n]);
            }
            cursor+=count;
        }
        for(auto& plugin:plugins)maximumScratch=std::max(maximumScratch,plugin->bytes());
        if(cases++)std::cout<<',';
        std::cout<<"{\"rate\":"<<rate<<",\"initial_block\":"<<block<<",\"mode\":"<<(1<<mode)<<",\"mode_automation\":"<<(dynamic?"true":"false")<<",\"legacy\":";
        printErrors(errors[0]);std::cout<<",\"ordered\":";printErrors(errors[1]);std::cout<<",\"cmsis\":";printErrors(errors[2]);std::cout<<'}'<<std::flush;
        require(errors[0].unequal==0,"Default backend differs from frozen source");
        require(errors[1].unequal==0,"Order-preserving backend differs from frozen source");
        require(errors[2].maximum<=1e-4,"CMSIS output exceeds declared implementation bug guard");
        if(mode==0 && !dynamic)require(errors[2].unequal==0,"CMSIS altered bypassed 1x path");
    }
    std::cout<<"],\"case_count\":"<<cases<<",\"maximum_added_scratch_bytes\":"<<maximumScratch<<",\"totals\":{\"legacy\":";
    printErrors(total[0]);std::cout<<",\"ordered\":";printErrors(total[1]);std::cout<<",\"cmsis\":";printErrors(total[2]);std::cout<<"}}\n";
}
volatile double checksumSink=0;
static void benchmark(const std::array<std::unique_ptr<Library>,4>& libs) {
    std::cout<<"{\"measurements\":[";bool first=true;
    // Rotate backend order between cases; never time competing workers.
    for(int pass=0;pass<3;++pass)for(int block:{32,128,512})for(int mode=0;mode<4;++mode) {
        const int rate=48000;
        std::array<std::vector<float>,4> data;
        for(auto& v:data)v.resize(std::size_t(block));
        for(int n=0;n<block;++n){data[0][n]=float(.3*std::sin(n*.17));data[1][n]=float(.2*std::cos(n*.07));}
        for(int order=0;order<3;++order) {
            const int which=1+(order+mode+block/32+pass)%3;
            Plugin plugin(*libs[which],rate,block,mode);
            float* in[]{data[0].data(),data[1].data()};float* out[]{data[2].data(),data[3].data()};
            const auto operation=[&]{plugin.e->processReplacing(plugin.e,in,out,block);};
            const auto calibration=dsp_lab::benchmark::measure(operation,128,64,1);
            const auto iterations=std::min<std::size_t>(32768,std::max<std::size_t>(64,std::size_t(40000000./std::max(calibration.medianNanoseconds,1.))));
            const auto timing=dsp_lab::benchmark::measure(operation,64,iterations,7);
            std::array<double,256> callbacks{};
            for(auto& value:callbacks) {
                const auto start=std::chrono::steady_clock::now();operation();
                const auto stop=std::chrono::steady_clock::now();
                value=std::chrono::duration<double,std::nano>(stop-start).count();
            }
            std::sort(callbacks.begin(),callbacks.end());
            for(int c=2;c<4;++c)for(float v:data[c])checksumSink+=v;
            if(!first)std::cout<<',';first=false;
            const char* name=which==1?"legacy":which==2?"ordered":"cmsis";
            std::cout<<"{\"backend\":\""<<name<<"\",\"pass\":"<<pass<<",\"rate\":"<<rate<<",\"block\":"<<block<<",\"oversampling\":"<<(1<<mode)<<",\"median_ns\":"<<timing.medianNanoseconds<<",\"min_ns\":"<<timing.minimumNanoseconds<<",\"max_ns\":"<<timing.maximumNanoseconds<<",\"iterations\":"<<timing.iterations<<",\"repeats\":"<<timing.repeats<<",\"callback_p99_ns\":"<<callbacks[253]<<",\"callback_max_ns\":"<<callbacks.back()<<",\"added_fir_scratch_bytes\":"<<plugin.bytes()<<'}'<<std::flush;
        }
    }
    std::cout<<"],\"checksum\":"<<checksumSink<<"}\n";
}
int main(int argc,char** argv){try {
#if defined(__linux__)
    // Bound standalone device runs without requiring a firmware timeout utility.
    alarm(600);
#endif
    require(argc==6,"Expected compare|benchmark plus frozen, legacy, ordered, CMSIS library paths");
    std::array<std::unique_ptr<Library>,4> libs;
    for(int i=0;i<4;++i)libs[i]=std::make_unique<Library>(argv[i+2]);
    std::cout<<std::setprecision(17);
    if(std::string(argv[1])=="compare")compare(libs);
    else if(std::string(argv[1])=="benchmark")benchmark(libs);
    else throw std::runtime_error("Unknown operation");
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
