#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "../plugins/Fatstack/src/Fatstack.cpp"
#include <iostream>
#include <stdexcept>

static void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
int main() {
 try {
    int cases=0;
    for(int rate:{44100,48000,96000})for(int channel:{0,1})
    for(float sample:{std::nextafter(1.f,0.f),1.f,std::nextafter(1.f,2.f),-1.f,-1.25f,2.2f,-2.2f}) {
        FatstackSkin plugin;plugin.set(4,0);plugin.set(6,0);plugin.prepare(rate,128);
        std::array<std::array<float,128>,4> buffers{};
        const float* input[]={buffers[0].data(),buffers[1].data()};
        float* output[]={buffers[2].data(),buffers[3].data()};
        int processed=0;
        auto renderTo=[&](int end) {
            while(processed<end) {
                const int count=std::min(128,end-processed);
                buffers[0].fill(0);buffers[1].fill(0);
                if(processed==0)buffers[size_t(channel)][0]=sample;
                mpc::ProcessContext context;context.inputs=input;context.outputs=output;
                context.numInputs=context.numOutputs=2;context.numFrames=count;plugin.process(context);
                processed+=count;
            }
        };
        renderTo(128);
        const bool clipped=std::abs(sample)>=1;
        require(plugin.param(7).max==6&&plugin.param(10).max==6,"Meters do not expose +6 dB headroom");
        require(plugin.getBool(11+channel)==clipped,"Input clipping threshold or channel is wrong");
        // In dry mode at unity, Output sees the same impulse after 32 frames.
        require(plugin.getBool(13+channel)==clipped,"Output clipping threshold or latency is wrong");
        require(!plugin.getBool(11+1-channel)&&!plugin.getBool(13+1-channel),"Clip leaked to the silent channel");
        if(clipped) {
            const double peakDb=20*std::log10(std::abs(double(sample)));
            const double inputExpected=std::min(6.0,peakDb-20*127/(.3*rate*std::log(10.0)));
            const double outputExpected=std::min(6.0,peakDb-20*95/(.3*rate*std::log(10.0)));
            require(std::abs(plugin.get(7+channel)-inputExpected)<1e-4,"Input meter does not follow its release envelope");
            require(std::abs(plugin.get(9+channel)-outputExpected)<1e-4,"Output meter does not follow its delayed release envelope");
        }
        const int hold=int(std::lround(.75*rate));
        renderTo(rate/4);
        if(clipped) {
            require(plugin.getBool(11+channel)&&plugin.getBool(13+channel),"Clip indication expired before the hold interval");
            require(plugin.get(7+channel)<0&&plugin.get(9+channel)<0,"Meter bar froze while the clip indicator was holding");
        }
        renderTo(hold);
        require(plugin.getBool(11+channel)==clipped,"Short clip did not hold for 750 ms");
        if(clipped)require(plugin.get(7+channel)<-10,"Meter bar did not release independently of clip hold");
        renderTo(hold+1);
        require(!plugin.getBool(11+channel),"Input clip hold did not expire");
        renderTo(hold+33);
        require(!plugin.getBool(13+channel),"Output clip hold did not expire after delayed impulse");
        plugin.reset();
        for(int i=11;i<15;++i)require(!plugin.getBool(i)&&!plugin.param(i).automatable,"Clip flag reset/automation is wrong");
        ++cases;
    }
    FatstackSkin boosted;boosted.set(0,10);boosted.set(4,0);boosted.set(6,0);boosted.prepare(48000,128);
    std::array<float,128> in{},outL{},outR{};in.fill(.5f);
    const float* inputs[]={in.data(),in.data()};float* outputs[]={outL.data(),outR.data()};
    mpc::ProcessContext context;context.inputs=inputs;context.outputs=outputs;
    context.numInputs=context.numOutputs=2;context.numFrames=128;boosted.process(context);
    require(!boosted.getBool(11)&&!boosted.getBool(12),"Clean input was marked clipping");
    require(boosted.getBool(13)&&boosted.getBool(14),"Post-fader Output clipping was missed");
    require(std::abs(boosted.get(9)-float(10+20*std::log10(.5)))<1e-4,"Output meter does not show the post-fader overload amount");
    for(int poll=0;poll<21;++poll)require(boosted.serviceMeterIdle()==1,"Idle timer stopped");
    require(!boosted.getBool(13)&&!boosted.getBool(14),"Clip hold stuck after audio callbacks stopped");
    require(boosted.get(9)==-60&&boosted.get(10)==-60,"Stopped meters retained an old overrange level");
    // A smaller continuing overload must take over as the live peak envelope
    // releases; a held clip flag must not retain the largest bar height.
    FatstackSkin falling;falling.set(4,0);falling.set(6,0);falling.prepare(48000,128);
    std::array<float,128> signal{},low{},right{};
    const float* peakInputs[]={signal.data(),signal.data()};float* peakOutputs[]={low.data(),right.data()};
    context.inputs=peakInputs;context.outputs=peakOutputs;
    for(int block=0;block<400;++block) {
        signal.fill(block==0?1.9f:1.1f);falling.process(context);
    }
    require(std::abs(falling.get(7)-float(20*std::log10(1.1)))<.001f,"A lower continuing overload did not replace the old peak");
    std::cout<<"PASS "<<cases<<" signed/adjacent-float/stereo/rate threshold cases; 750 ms clip-only hold/expiry/reset; live-bar release; post-fader Output clipping\n";
    return 0;
 }catch(const std::exception& error){std::cerr<<"FAIL "<<error.what()<<'\n';return 1;}
}
