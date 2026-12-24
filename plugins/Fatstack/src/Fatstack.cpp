// Keep implicit contraction off, including SDK parameter conversions.
// Deliberate fused operations are expressed with std::fma below.
#if defined(__clang__)
#pragma clang fp contract(off)
#endif
#include "mpc_plugin.h"
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include "FastApproxMath.h"
#include "DynamicsMath.h"
#include "ColorFilter.h"
#include "ColorRamp.h"
#include "FloatGainMapping.h"
#include "ControlTargets.h"
#include "ControlSmoothing.h"
#include "HighpassControl.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

// Independently measured response model; public fastapprox math is adapted
// under BSD-3-Clause in FastApproxMath.h. Signal flow:
// high-pass/EQ -> Float input Gain -> linked peak compression -> Float
// Fatness makeup -> Float soft limiter. Numerical forcing and state clocks
// follow the measured callback/filter lifecycle; no transport delay is fitted.
// Plugin identity and parameter IDs/order retain v0.1 project compatibility.
namespace {
struct Coefficients { double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0; };
struct Biquad {
    Coefficients c;
    double x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    void reset() { x1 = x2 = y1 = y2 = 0; }

    // Float state and explicit FMA order; the current-input bias does not
    // enter the stored input histories. Used by both HP stages and Color.
    double processColorFloat(double x,float bias) {
        const float input=static_cast<float>(x);
        volatile float current=input+bias;
        // Shared arithmetic only: bias/history and failure reset stay local.
        const float y=dsp_lab::runtime::biquadValue<dsp_lab::runtime::BiquadArithmetic::fused>(
            float(current),float(c.b0),float(c.b1),float(c.b2),float(c.a1),float(c.a2),
            float(x1),float(x2),float(y1),float(y2));
        if (!std::isfinite(y)) { reset(); return 0; }
        x2=x1;x1=input;y2=y1;y1=y;return y;
    }
    double process(double x) {
        const double y = dsp_lab::runtime::biquadValue<dsp_lab::runtime::BiquadArithmetic::sequential>(
            x,c.b0,c.b1,c.b2,c.a1,c.a2,x1,x2,y1,y2);
        x2 = x1; x1 = x; y2 = y1; y1 = y;
        return y;
    }
};
double colorFrequency(double color) {
    if (color <= 0) return 40;
    return fatstackControls::colorFrequency(static_cast<float>(color));
}
Coefficients colorFilter(double rate,double frequency,double gainDb) {
    const auto c=fatstackColor::peaking(rate,static_cast<float>(frequency),static_cast<float>(gainDb),.71f);
    return {c[0],c[1],c[2],c[3],c[4]};
}
struct ColorStorageState {
    fatstackColor::CoefficientRamp ramp;
    fatstackColor::Coefficients requested{1,0,0,0,0};
    void reset(){requested={1,0,0,0,0};ramp.reset(requested);}
    void refresh(const std::array<double,5>& values,bool activation) {
        fatstackColor::Coefficients target;
        for(int j=0;j<5;++j)target[j]=static_cast<float>(values[j]);
        requested=target;
        if(activation)ramp.resume(target);
        ramp.refresh(target,32);
    }
    Coefficients emitAndAdvance() {
        const auto c=ramp.current();ramp.endFrame();
        return {c[0],c[1],c[2],c[3],c[4]};
    }
};
double processingRate(double rate) {
    return std::isfinite(rate) ? std::clamp(rate, 8000.0, 384000.0) : 44100.0;
}
double db(double value) { return std::pow(10.0, value / 20); }
float smoothFloat(float state, float target, float decay) {
    // A fused decay with stagnation snapping is part of the measured model.
    return dsp_lab::runtime::smooth<float,dsp_lab::runtime::SmoothingForm::fusedDecay,
        dsp_lab::runtime::Settle::stagnation>(state,target,decay);
}

}


// Each stereo stage wakes on its input and sleeps only after one second
// with both input and output below the measured public -100 dB boundary.
// Detection and timeout updates follow chunks of at most 64 host frames.
struct IdleGate {
    // Exact fastapprox decibels(-100.f), measured independently at 48/96 kHz.
    static constexpr double threshold = 0x1.4f8bp-17;
    bool awake = false;
    uint64_t quiet = 0;
    static bool hot(const double* a, const double* b, int count) {
        for (int n=0; n<count; ++n)
            if (std::max(std::abs(a[n]),std::abs(b[n])) > threshold) return true;
        return false;
    }
    bool begin(const double* a,const double* b,int count) {
        if (hot(a,b,count)) { awake=true; quiet=0; }
        return awake;
    }
    void end(const double* a,const double* b,const double* c,const double* d,int count,double rate) {
        if (!awake) { quiet+=static_cast<uint64_t>(count);return; }
        if (hot(a,b,count) || hot(c,d,count)) quiet=0;
        else quiet+=static_cast<uint64_t>(count);
        if (quiet >= static_cast<uint64_t>(rate)) awake=false;
    }
};

class Fatstack : public mpc::Plugin {
public:
    static mpc::PluginInfo makeInfo() {
        mpc::PluginInfo info;
        info.name = "Fatstack"; info.vendor = "FreqHeads";
        info.uniqueId = MPC_FOURCC('C', 'n', 'F', 's'); info.version = 1300;
        info.isInstrument = false; info.numInputs = 2; info.numOutputs = 2;
        return info;
    }
    Fatstack() : mpc::Plugin(makeInfo()) {
        using namespace mpc;
        addParam(floatParam("output", "Output", -24.f, 6.f, 0.f, "dB", 1));
        addParam(floatParam("fatness", "Fatness", 0.f, 100.f, 0.f, "%", 0));
        addParam(floatParam("color", "Color", 0.f, 100.f, 0.f, "%", 0));
        addParam(floatParam("gain", "Gain", -36.f, 36.f, 0.f, "dB", 1));
        addProgram("Init", {0, 0, 0, 0});
        addProgram("House Bass", {-3, 55, 35, 0});
        addProgram("Drum Bus", {-3, 35, 55, 0});
        addProgram("Supersaw", {-4, 50, 65, 0});
        addProgram("Festival Drop", {-5, 80, 65, 0});
        addProgram("Warm Vocals", {-2, 20, 35, 0});
        addProgram("Master Glue", {-1, 12, 50, 0});
    }
#ifdef FATSTACK_LIMITER_ISLAND
    // Experimental observer only: the legacy base-rate graph is never modified.
    // The wrapper owns interpolation, latency and rate-specific FIR histories.
    using LimiterObserver = void(*)(void*,const double*,const double*,const float*,
        const float*,const float*,const double*,bool,bool,int);
    void setLimiterObserver(LimiterObserver observer,void* state) {
        limiterObserver=observer;limiterObserverState=state;
    }
#endif
    bool lifecyclePrepared() const { return preparedOnce; }
    void deferSdkPrepare() { sdkPrepareHandled=true; }
    void publicRateNotify(double rate) {
        if(!preparedOnce)return;
        const double previousRate=sampleRate;
        sampleRate=processingRate(rate);
        smooth=1-std::exp(-1/(.015*sampleRate));
        controlDecay=fatstackHighpass::controlDecay(sampleRate);
        for(auto& channel:filters)for(auto& filter:channel)filter.reset();
        for(int j=0;j<2;++j){
            highpassStages[j].coefficients=fatstackHighpass::target(hpDesignRate,j?30.f:20.f);
            highpassStages[j].increment={};highpassStages[j].remaining=0;hpBiasRemaining[j]=0;
        }
        if(sampleRate!=previousRate)colorStorage.requested=fatstackColor::peaking(sampleRate,colorFrequencyState,colorGainState,.71f);
        colorStorage.ramp.resume(colorStorage.requested);colorFrames=0;
    }
    void prepare(double rate, int) override {
        if(preparedOnce) {
            if(sdkPrepareHandled)sdkPrepareHandled=false;
            else publicRateNotify(rate);
            return;
        }
        sampleRate = processingRate(rate);
        smooth = 1 - std::exp(-1 / (.015 * sampleRate));
        controlDecay = fatstackHighpass::controlDecay(sampleRate);
        hpDesignRate=sampleRate;reset();preparedOnce=true;
    }
    void reset() override {

        highpassStages[0].reset(sampleRate, 20.f);
        highpassStages[1].reset(sampleRate, 30.f);
        hpBiasRemaining[0]=hpBiasRemaining[1]=0;
        idleGates = {}; compressorEnvelopeGate = {}; compressorResetPending = false;
        envelope = 0; thresholdState = fatstackDynamics::threshold(0.f);
        frameCount = 0;
        for (auto& channel : filters) for (auto& filter : channel) filter.reset();
        colorStorage.reset();
        colorFrames = colorSleepFrames = 0;
        inputSleepFrames = thresholdSleepFrames = makeupSleepFrames = kneeSleepFrames = 0;
        colorActive = false;
        for (auto& channel : filters) channel[2].c = {};
        makeupDbState = 1;
        kneeState = .9f;
        colorGainState = 0; inputGainState = 0;
        colorFrequencyState = 40;
        outputGain = db(value(0));
    }

    void process(mpc::ProcessContext& context) override {
        if (context.numInputs < 1 || context.numOutputs < 1 || context.numFrames <= 0) return;
        // This floor changes once per original host callback, before the
        // internal 64-frame chunks. Preserve its phase across DSP resets.
        callbackFloor=-callbackFloor;
        const float fatnessPercent=static_cast<float>(value(1));
        const float colorPercent=static_cast<float>(value(2));
        const double color=std::clamp(double(fatstackControls::fraction(colorPercent)),0.0,1.0);
        const double targetFrequency=colorFrequency(color), targetColorGain=(color<=0?0.:8.f*fatstackMath::pow(static_cast<float>(color),1.f));
        const float frequencyTarget = static_cast<float>(targetFrequency);
        const float gainTarget = static_cast<float>(targetColorGain);
        const double targetInputGain=value(3), targetOutput=db(value(0));
        const float targetMakeupDb=fatstackControls::makeup(fatnessPercent);
        const float targetKnee=.9f+.1f*static_cast<float>(color);
        const float targetThreshold=fatstackDynamics::threshold(fatstackControls::fraction(fatnessPercent));
        struct Controls {
            double inGain, rawMakeup, outGain;
            float threshold,knee,colorFrequency,colorGain,colorBias;
            bool colorBypass;
            Coefficients hp[2],eq;
        };
        for (int offset=0;offset<context.numFrames;offset+=64) {
            const int count=std::min(64,context.numFrames-offset);
            // Dirty membership precedes absorption and belongs to each
            // internal chunk. Sleeping controls retain their actual state.
            const bool colorPending = colorFrequencyState != frequencyTarget || colorGainState != gainTarget;
            const bool thresholdPending = thresholdState != targetThreshold;
            auto absorb=[&](float& state,float target) {
                if(controlDecay>0.f && std::fma(controlDecay,state-target,target)==state)state=target;
            };
            absorb(colorFrequencyState,frequencyTarget);absorb(colorGainState,gainTarget);
            absorb(inputGainState,static_cast<float>(targetInputGain));
            absorb(thresholdState,targetThreshold);absorb(makeupDbState,targetMakeupDb);absorb(kneeState,targetKnee);
            double a[2][64]={},b[2][64]={}; Controls p[64];
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n) {
                const double x=context.inputs[ch<context.numInputs?ch:0][offset+n];
                a[ch][n]=std::isfinite(x)?static_cast<float>(static_cast<float>(x)+callbackFloor):0;
            }
            for(int n=0;n<count;++n) {
                outputGain+=smooth*(targetOutput-outputGain);
                p[n].eq={};p[n].colorBias=0;p[n].colorBypass=true;p[n].colorFrequency=colorFrequencyState;p[n].colorGain=colorGainState;
                p[n].outGain=outputGain;
                ++frameCount;
            }
            for(int stage=0;stage<3;++stage) {
                // A sleeping dirty filter requests reset before the wake scan.
                if(stage==2 && !idleGates[stage].awake && colorPending)colorActive=false;
                const bool awake=idleGates[stage].begin(a[0],a[1],count);
                if(stage==2 && !awake) {
                    colorSleepFrames += static_cast<uint64_t>(count);
                    if (colorPending) colorActive = false;
                }
                if(stage==2 && awake)for(int n=0;n<count;++n) {
                    uint64_t exponent=colorSleepFrames+1;colorSleepFrames=0;
                    float factor=1.f,base=controlDecay;
                    while(exponent){if(exponent&1u)factor*=base;exponent>>=1u;if(exponent)base*=base;}
                    colorFrequencyState=smoothFloat(colorFrequencyState,static_cast<float>(targetFrequency),factor);
                    colorGainState=smoothFloat(colorGainState,static_cast<float>(targetColorGain),factor);
                    p[n].colorFrequency=colorFrequencyState;p[n].colorGain=colorGainState;

                    if(p[n].colorGain==0.f){colorActive=false;continue;}p[n].colorBypass=false;
                    const bool first=!colorActive;
                    if(first){colorActive=true;colorFrames=0;for(int ch=0;ch<2;++ch)filters[ch][2].reset();}
                    if((colorFrames&31u)==0) {
                        const auto t=colorFilter(sampleRate,p[n].colorFrequency,p[n].colorGain);
                        colorStorage.refresh({t.b0,t.b1,t.b2,t.a1,t.a2},first);
                    }
                    p[n].colorBias=colorStorage.ramp.bias();p[n].eq=colorStorage.emitAndAdvance();++colorFrames;
                }

                float hpCurrentBias[64]={};
                if(stage<2 && awake)for(int n=0;n<count;++n) {
                    // Each active filter flips its current-input bias every
                    // 32 frames. Sleep pauses this clock. Histories store
                    // the input before this filter-local bias is added.
                    if(hpBiasRemaining[stage]==0) {
                        hpBias[stage]=-hpBias[stage];hpBiasRemaining[stage]=32;
                    }
                    hpCurrentBias[n]=hpBias[stage];--hpBiasRemaining[stage];
                }

                // Each HP node advances its own Float coefficient ramp only
                // during active processing, before its channels consume audio.
                if(stage<2) for(int n=0;n<count;++n) {
                    const auto& c=highpassStages[stage].coefficients;
                    p[n].hp[stage]={c[0],c[1],c[2],c[3],c[4]};
                    if(awake) highpassStages[stage].endActiveFrame();
                }

                for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n) {
                    filters[ch][stage].c=stage<2?p[n].hp[stage]:p[n].eq;
                    b[ch][n]=!awake?a[ch][n]:(stage<2)
                        ?filters[ch][stage].processColorFloat(a[ch][n],hpCurrentBias[n])
                        :stage==2?(p[n].colorBypass?a[ch][n]:filters[ch][stage].processColorFloat(a[ch][n],p[n].colorBias)):filters[ch][stage].process(a[ch][n]);
                }
                idleGates[stage].end(a[0],a[1],b[0],b[1],count,sampleRate);
                for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            }
            const bool gainAwake=idleGates[3].begin(a[0],a[1],count);
            const float inputWakeDecay=gainAwake?fatstackControls::elapsedDecay(controlDecay,inputSleepFrames+1):controlDecay;
            if(gainAwake)inputSleepFrames=0;else inputSleepFrames+=static_cast<uint64_t>(count);
            for(int n=0;n<count;++n) {
                if(gainAwake)inputGainState=smoothFloat(inputGainState,static_cast<float>(targetInputGain),n==0 ? inputWakeDecay : controlDecay);
                p[n].inGain=fatstackMath::decibels(inputGainState);
            }
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=gainAwake?fatstackDynamics::multiply(static_cast<float>(a[ch][n]),static_cast<float>(p[n].inGain)):a[ch][n];
            idleGates[3].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            // Threshold/envelope belong to the compressor; makeup is a
            // separate stage whose own input is the compressor's output.
            if (!compressorEnvelopeGate.awake && thresholdPending)
                compressorResetPending = true;
            const bool envelopeAwake=compressorEnvelopeGate.begin(a[0],a[1],count);
            const float thresholdWakeDecay=envelopeAwake?fatstackControls::elapsedDecay(controlDecay,thresholdSleepFrames+1):controlDecay;
            if(envelopeAwake)thresholdSleepFrames=0;else thresholdSleepFrames+=static_cast<uint64_t>(count);
            if (envelopeAwake && compressorResetPending) {
                envelope = 0; compressorResetPending = false;
            }
            double preMakeup[2][64]={};
            for(int n=0;n<count;++n) {
                if(envelopeAwake)thresholdState=smoothFloat(thresholdState,targetThreshold,n==0?thresholdWakeDecay:controlDecay);
                p[n].threshold=thresholdState;
                const float left=static_cast<float>(a[0][n]),right=static_cast<float>(a[1][n]);
                const float level=std::max(std::abs(left),std::abs(right));
                if(envelopeAwake)envelope=fatstackDynamics::envelope(envelope,level);
                const float reduction=fatstackDynamics::reduction(static_cast<float>(envelope),p[n].threshold);
                for(int ch=0;ch<2;++ch)
                    preMakeup[ch][n]=envelopeAwake?static_cast<float>(a[ch][n])*reduction:a[ch][n];
            }
            compressorEnvelopeGate.end(a[0],a[1],preMakeup[0],preMakeup[1],count,sampleRate);
            const bool makeupAwake=idleGates[4].begin(preMakeup[0],preMakeup[1],count);
            const float makeupWakeDecay=makeupAwake?fatstackControls::elapsedDecay(controlDecay,makeupSleepFrames+1):controlDecay;
            if(makeupAwake)makeupSleepFrames=0;else makeupSleepFrames+=static_cast<uint64_t>(count);
            for(int n=0;n<count;++n) {
                if(makeupAwake)makeupDbState=smoothFloat(makeupDbState,targetMakeupDb,n==0?makeupWakeDecay:controlDecay);
                p[n].rawMakeup=fatstackMath::decibels(makeupDbState);
                for(int ch=0;ch<2;++ch)
                    b[ch][n]=makeupAwake?static_cast<float>(static_cast<float>(preMakeup[ch][n])*static_cast<float>(p[n].rawMakeup)):preMakeup[ch][n];
            }
            idleGates[4].end(preMakeup[0],preMakeup[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            // The fixed pre/post gains and saturator are independent graph
            // nodes, each with its own input/output activity and quiet clock.
            const bool preLimitAwake=idleGates[5].begin(a[0],a[1],count);
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=preLimitAwake?fatstackDynamics::multiply(static_cast<float>(a[ch][n]),fatstackMath::decibels(.1f)):a[ch][n];
            idleGates[5].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
#ifdef FATSTACK_LIMITER_ISLAND
            double islandInputs[2][64];
            if(limiterObserver)for(int ch=0;ch<2;++ch)std::copy(a[ch],a[ch]+count,islandInputs[ch]);
#endif
            const bool limitAwake=idleGates[6].begin(a[0],a[1],count);
            const float kneeWakeDecay=limitAwake?fatstackControls::elapsedDecay(controlDecay,kneeSleepFrames+1):controlDecay;
            if(limitAwake)kneeSleepFrames=0;else kneeSleepFrames+=static_cast<uint64_t>(count);
            for(int n=0;n<count;++n){if(limitAwake)kneeState=smoothFloat(kneeState,targetKnee,n==0 ? kneeWakeDecay : controlDecay);p[n].knee=kneeState;}
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=limitAwake?(
#ifdef FATSTACK_LIMITER_ISLAND
                    limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? std::copysign(1.0,a[ch][n]) :
#endif
                    fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee)):a[ch][n];
            idleGates[6].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<2;++ch)std::copy(b[ch],b[ch]+count,a[ch]);
            const bool postLimitAwake=idleGates[7].begin(a[0],a[1],count);
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)
                b[ch][n]=postLimitAwake?fatstackDynamics::multiply(static_cast<float>(a[ch][n]),fatstackMath::decibels(-.1f)):a[ch][n];
            idleGates[7].end(a[0],a[1],b[0],b[1],count,sampleRate);
            for(int ch=0;ch<std::min(context.numOutputs,2);++ch)for(int n=0;n<count;++n)
                context.outputs[ch][offset+n]=static_cast<float>(b[ch][n]*p[n].outGain);
#ifdef FATSTACK_LIMITER_ISLAND
            if(limiterObserver) {
                float knees[64];double gains[64];
                for(int n=0;n<count;++n){knees[n]=p[n].knee;gains[n]=p[n].outGain;}
                limiterObserver(limiterObserverState,islandInputs[0],islandInputs[1],knees,
                    context.outputs[0]+offset,context.outputs[context.numOutputs>1?1:0]+offset,
                    gains,limitAwake,postLimitAwake,count);
            }
#endif
        }
    }

private:
#ifdef FATSTACK_LIMITER_ISLAND
    LimiterObserver limiterObserver=nullptr;
    void* limiterObserverState=nullptr;
#endif
    double value(int index) const {
        const float normalized = getNormalised(index);
        const double result = index == 3 ? fatstackParameters::gainPlain(normalized)
            : param(index).toPlain(normalized);
        if (!std::isfinite(result)) return double(param(index).def);
        // Decode the exact nominal 0 dB anchor without a float FMA residue.
        // Adjacent automation values keep their ordinary continuous mapping.
        if (index == 0 && normalized == param(0).toNormalised(0.f)) return 0;
        return result;
    }
    // HP1, HP2, Color, Input Gain, makeup, pre Gain, limiter, post Gain.
    // The compressor separately owns its threshold, envelope and activity.
    std::array<IdleGate,8> idleGates{};
    IdleGate compressorEnvelopeGate;
    bool compressorResetPending = false;
    float callbackFloor=1.e-18f;
    float hpBias[2]={1.e-18f,1.e-18f};
    unsigned hpBiasRemaining[2]={};
    std::array<fatstackHighpass::Stage, 2> highpassStages{};
    std::array<std::array<Biquad, 3>, 2> filters{};
    ColorStorageState colorStorage;
    uint64_t colorFrames=0,colorSleepFrames=0;bool colorActive=false;
    uint64_t inputSleepFrames=0,thresholdSleepFrames=0,makeupSleepFrames=0,kneeSleepFrames=0;
    bool preparedOnce=false,sdkPrepareHandled=false;double hpDesignRate=44100;
    double sampleRate = 44100, smooth = .001, envelope = 0;
    double outputGain = 1;
    float inputGainState = 0, colorFrequencyState = 40, colorGainState = 0, makeupDbState = 1, controlDecay = .99773406982421875f;
    float kneeState = .9f;
    float thresholdState = 1;
    uint64_t frameCount = 0;
};
// Lifecycle adaptation is local to this effect; the shared SDK stays unchanged.
template<class Processor>
VstIntPtr fatstackCoreLifecycleDispatcher(AEffect* effect,VstInt32 opcode,VstInt32 index,
                                         VstIntPtr value,void* data,float option) {
    auto* processor=static_cast<Processor*>(mpc::detail::self(effect));
    if(processor && processor->lifecyclePrepared()) {
        if(opcode==effSetSampleRate) {
            processor->publicRateNotify(option);
            processor->deferSdkPrepare();
        } else if(opcode==effSetBlockSize)processor->deferSdkPrepare();
        if(opcode==effMainsChanged && value!=0)return 0;
    }
    return mpc::detail::dispatcher(effect,opcode,index,value,data,option);
}
#undef MPC_PLUGIN_ENTRY_BODY
#define MPC_PLUGIN_ENTRY_BODY(PluginClass) \
    { \
        if(host && host(nullptr,audioMasterVersion,0,0,nullptr,0)==0)return nullptr; \
        auto* effect=mpc::detail::createEffect(new PluginClass(),host); \
        if(effect)effect->dispatcher=&fatstackCoreLifecycleDispatcher<PluginClass>; \
        return effect; \
    }
MPC_PLUGIN_ENTRY(Fatstack)
