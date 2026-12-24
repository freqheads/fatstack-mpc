#include "FatstackCore.h"
#include "FloatGainMapping.h"
#include <chrono>
#include <cstdio>
#include <memory>
#include <limits>
#include <thread>
#include <vector>

// Experimental build-only selection. The released/default path stays 0.
#ifndef FATSTACK_FIR_BACKEND
#define FATSTACK_FIR_BACKEND 0
#endif
#if FATSTACK_FIR_BACKEND == 1
#include <dsp_lab/runtime_fir.hpp>
#elif FATSTACK_FIR_BACKEND == 2
#include <dsp_lab/runtime_cmsis_fir.hpp>
#elif FATSTACK_FIR_BACKEND != 0
#error Unsupported FATSTACK_FIR_BACKEND
#endif

#ifdef FATSTACK_LIMITER_ISLAND
#include "LimiterIsland.h"
#endif

// The oversampling wrapper owns its FIR constant independently of the core.
namespace { constexpr double pi = 3.14159265358979323846; }

// Skin-feature snapshot. The first four parameter IDs retain compatibility.
// Polyphase FIR oversampling, aligned dry/wet mixing, loudness compensation,
// and four non-automatable peak-meter parameters are added around the core.
class FatstackSkin final : public mpc::Plugin {
    static constexpr int maximumFactor = 8;
    static constexpr int latency = 32;
    static constexpr int transitionLength = 512;
    struct Engine {
        FatstackCore core;
        std::array<std::array<float, 64>, 2> inputHistory{}, directDelay{};
        std::array<std::array<float, 512>, 2> filteredHistory{};
        std::array<std::vector<float>, 2> upsampled;
        std::vector<double> taps;
        size_t inputCursor = 0, highCursor = 0;
        int factor = 1;
#if FATSTACK_FIR_BACKEND != 0
#if FATSTACK_FIR_BACKEND == 2
        using FirKernel = dsp_lab::runtime::CmsisFirF64;
#else
        using FirKernel = dsp_lab::runtime::FirF64;
#endif
        std::array<dsp_lab::runtime::PolyphaseFirF64<FirKernel>,2> upFilters;
        std::array<FirKernel,2> downFilters;
        std::array<std::vector<double>,2> baseDouble, highDouble;
        static constexpr int firChunk=64;
        void configureExperimentalFirs(int) {
            if(factor==1)return;
            constexpr int frames=firChunk;
            auto interpolationTaps=taps;
            // Powers-of-two scaling retains the released product's precision.
            for(auto& tap:interpolationTaps)tap*=factor;
            for(int channel=0;channel<2;++channel) {
                upFilters[channel].configure(interpolationTaps,unsigned(factor),std::size_t(frames));
                downFilters[channel].configure(taps,std::size_t(frames*factor),unsigned(factor));
                baseDouble[channel].resize(std::size_t(frames));
                highDouble[channel].resize(std::size_t(frames*factor));
            }
        }
        std::size_t firScratchBytes() const {
            std::size_t bytes=0;
            for(int c=0;c<2;++c)bytes+=upFilters[c].storageBytes()+downFilters[c].storageBytes()
                +(baseDouble[c].capacity()+highDouble[c].capacity())*sizeof(double);
            return bytes;
        }
#endif
        void prepare(double rate, int frames, int selectedFactor) {
            factor = selectedFactor;
            for (auto& values : upsampled) values.resize(static_cast<size_t>(frames * maximumFactor));
            taps.resize(static_cast<size_t>(32 * factor + 1));
            const double cutoff = .46 / factor;
            double total = 0;
            for (size_t i = 0; i < taps.size(); ++i) {
                const double t = double(i) - double(taps.size() - 1) / 2;
                const double sinc = t == 0 ? 2 * cutoff : std::sin(2 * pi * cutoff * t) / (pi * t);
                const double window = .42 - .5 * std::cos(2 * pi * double(i) / double(taps.size() - 1))
                    + .08 * std::cos(4 * pi * double(i) / double(taps.size() - 1));
                taps[i] = sinc * window; total += taps[i];
            }
            for (auto& tap : taps) tap /= total;
#if FATSTACK_FIR_BACKEND != 0
            configureExperimentalFirs(frames);
#endif
            core.prepare(rate * factor, frames * factor);
            reset();
        }
        void resizeScratch(int frames) {
            for (auto& values : upsampled) values.resize(static_cast<size_t>(frames * maximumFactor));
            // FIR kernels use fixed small chunks, independently of callback capacity.

        }
        void publicRateNotify(double rate) { core.publicRateNotify(rate * factor); }
        void reset() {
#if FATSTACK_FIR_BACKEND != 0
            if(factor>1)for(int c=0;c<2;++c){upFilters[c].reset();downFilters[c].reset();}
#endif
            core.reset(); inputCursor = highCursor = 0;
            for (auto& v : inputHistory) v.fill(0);
            for (auto& v : directDelay) v.fill(0);
            for (auto& v : filteredHistory) v.fill(0);
        }
        void parameters(float fatness, float color, float gain) {
            core.set(0, 0); core.set(1, fatness); core.set(2, color); core.setNormalised(3, gain);
        }
        void render(const float* const* inputs, int channels, int offset, int count, float* const* output) {
#if FATSTACK_FIR_BACKEND != 0
            if(factor>1) {
                for(int channel=0;channel<2;++channel)for(int begin=0;begin<count;begin+=firChunk) {
                    const int chunk=std::min(firChunk,count-begin);
                    for(int n=0;n<chunk;++n) {
                        float sample=inputs[channel<channels?channel:0][offset+begin+n];
                        if(!std::isfinite(sample))sample=0;
                        baseDouble[channel][std::size_t(n)]=sample;
                    }
                    upFilters[channel].process(baseDouble[channel].data(),highDouble[channel].data(),std::size_t(chunk));
                    for(int n=0;n<chunk*factor;++n)upsampled[channel][std::size_t(begin*factor+n)]=static_cast<float>(highDouble[channel][std::size_t(n)]);
                }
                inputCursor+=std::size_t(count);
            } else
#endif
            {
            for (int n = 0; n < count; ++n) {
                for (int channel = 0; channel < 2; ++channel) {
                    float sample = inputs[channel < channels ? channel : 0][offset + n];
                    if (!std::isfinite(sample)) sample = 0;
                    inputHistory[static_cast<size_t>(channel)][inputCursor & 63u] = sample;
                    for (int phase = 0; phase < factor; ++phase) {
                        double value = sample;
                        if (factor != 1) {
                            value = 0;
                            for (size_t k = 0, tap = static_cast<size_t>(phase); tap < taps.size(); ++k, tap += static_cast<size_t>(factor))
                                value += inputHistory[static_cast<size_t>(channel)][(inputCursor - k) & 63u] * taps[tap] * factor;
                        }
                        upsampled[static_cast<size_t>(channel)][static_cast<size_t>(n * factor + phase)] = static_cast<float>(value);
                    }
                }
                ++inputCursor;
            }
            }
            const float* in[2] = {upsampled[0].data(), upsampled[1].data()};
            float* out[2] = {upsampled[0].data(), upsampled[1].data()};
            mpc::ProcessContext context;
            context.inputs = in; context.outputs = out; context.numInputs = context.numOutputs = 2;
            context.numFrames = count * factor;
            core.process(context);
#if FATSTACK_FIR_BACKEND != 0
            if(factor>1) {
                for(int channel=0;channel<2;++channel)for(int begin=0;begin<count;begin+=firChunk) {
                    const int chunk=std::min(firChunk,count-begin);
                    for(int n=0;n<chunk*factor;++n)highDouble[channel][std::size_t(n)]=upsampled[channel][std::size_t(begin*factor+n)];
                    downFilters[channel].process(highDouble[channel].data(),baseDouble[channel].data(),std::size_t(chunk*factor));
                    for(int n=0;n<chunk;++n)output[channel][begin+n]=static_cast<float>(baseDouble[channel][std::size_t(n)]);
                }
                highCursor+=std::size_t(count*factor);
                return;
            }
#endif
            for (int n = 0; n < count; ++n) {
                for (int phase = 0; phase < factor; ++phase) {
                    for (int channel = 0; channel < 2; ++channel) {
                        const float sample = upsampled[static_cast<size_t>(channel)][static_cast<size_t>(n * factor + phase)];
                        filteredHistory[static_cast<size_t>(channel)][highCursor & 511u] = sample;
                        if (phase == 0) {
                            double value = 0;
                            if (factor == 1) {
                                directDelay[static_cast<size_t>(channel)][highCursor & 63u] = sample;
                                value = directDelay[static_cast<size_t>(channel)][(highCursor - latency) & 63u];
                            } else {
                                for (size_t tap = 0; tap < taps.size(); ++tap)
                                    value += filteredHistory[static_cast<size_t>(channel)][(highCursor - tap) & 511u] * taps[tap];
                            }
                            output[channel][n] = static_cast<float>(value);
                        }
                    }
                    ++highCursor;
                }
            }
        }
    };
public:
    static mpc::PluginInfo makeInfo() {
        auto info = FatstackCore::makeInfo(); info.version = 1300; info.latencySamples = latency;
        return info;
    }
    FatstackSkin() : mpc::Plugin(makeInfo()) {
        using namespace mpc;
        addParam(floatParam("output", "Output", -24, 12, 0, "dB", 1));
        addParam(floatParam("fatness", "Fatness", 0, 100, 0, "%", 0));
        addParam(floatParam("color", "Color", 0, 100, 0, "%", 0));
        addParam(floatParam("gain", "Gain", -36, 36, 0, "dB", 1));
        // Editable like the knobs and Mix: all engines are prepared in advance
        // and mode changes are crossfaded without allocation.
        addParam(choiceParam("oversampling", "Oversampling", {"1x", "2x", "4x", "8x"}, 0));
        addParam(boolParam("auto_gain", "Auto Gain", false));
        addParam(floatParam("mix", "Mix", 0, 100, 100, "%", 0));
        const char* ids[] = {"meter_in_l", "meter_in_r", "meter_out_l", "meter_out_r"};
        const char* names[] = {"In L", "In R", "Out L", "Out R"};
        for (int i = 0; i < 4; ++i) {
            auto meter = floatParam(ids[i], names[i], -60, 6, -60, "dBFS", 1);
            meter.automatable = false; addParam(meter);
        }
        const char* clipIds[] = {"clip_in_l", "clip_in_r", "clip_out_l", "clip_out_r"};
        const char* clipNames[] = {"Clip In L", "Clip In R", "Clip Out L", "Clip Out R"};
        for (int i = 0; i < 4; ++i) {
            auto clip = boolParam(clipIds[i], clipNames[i], false);
            clip.automatable = false; addParam(clip);
        }
        // UI-only popup state is appended so all existing parameter IDs/indices
        // remain stable. The native MPC MenuOverlay is blank for external VSTs.
        auto menu = choiceParam("ui_oversampling_menu", "Oversampling Menu", {"Closed", "Open"}, 0);
        menu.automatable = false; addParam(menu);
        auto mixMenu = choiceParam("ui_mix_popup", "Mix Popup", {"Closed", "Open"}, 0);
        mixMenu.automatable = false; addParam(mixMenu);
        // Output is neutral in the bank, but factory selection leaves the live
        // trim untouched. Saved chunks still restore every saved parameter.
        // Output, Fatness, Color, Gain, Oversampling, Auto Gain, Mix, meters, clip flags.
        addProgram("Init", {0, 0, 0, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("House Bass", {0, 55, 35, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("Drum Bus", {0, 35, 55, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("Supersaw", {0, 50, 65, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("Festival Drop", {0, 80, 65, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("Warm Vocals", {0, 20, 35, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
        addProgram("Master Glue", {0, 12, 50, 0, 0, 0, 100, -60, -60, -60, -60, 0, 0, 0, 0});
    }
#ifdef FATSTACK_FIR_BENCHMARK
    std::size_t benchmarkFirScratchBytes() const {
        std::size_t bytes=0;
#ifdef FATSTACK_LIMITER_ISLAND
        return island.storageBytes();
#elif FATSTACK_FIR_BACKEND != 0
        for(const auto& engine:engines)bytes+=engine.firScratchBytes();
#endif
        return bytes;
    }
#endif
#ifdef FATSTACK_LIMITER_ISLAND
    bool routeWithinCeiling()const{return island.routeWithinCeiling();}
    std::uint64_t monoSharedFrames() const{return island.monoSharedFrames();}
    void copyIslandCounters(std::uint64_t* values)const{island.counters(values);}
#endif
    ~FatstackSkin() override { stopPopupWorker(); }
    void startPopupWorker() {
        if (popupWorker.joinable() || !host_ || !effect_) return;
        popupWorkerRunning.store(true, std::memory_order_release);
        popupWorker = std::thread([this] {
            auto lastEdit = std::chrono::steady_clock::now();
            auto lastGeneration = mixEditGeneration.load(std::memory_order_acquire);
            while (popupWorkerRunning.load(std::memory_order_acquire)) {
                const auto now = std::chrono::steady_clock::now();
                const auto generation = mixEditGeneration.load(std::memory_order_acquire);
                if (!getBool(16) || !mixSelectionPending.load(std::memory_order_acquire)
                    || generation != lastGeneration) {
                    lastEdit = now;
                    lastGeneration = generation;
                } else if (now - lastEdit >= std::chrono::milliseconds(400)
                           && mixEditGeneration.load(std::memory_order_acquire) == generation) {
                    closeMixPopup();
                }
                bool closed = false;
                if (mixClosePending.exchange(false, std::memory_order_acq_rel)) {
                    notifyHostParameterChanged(16); closed = true;
                }
                if (menuClosePending.exchange(false, std::memory_order_acq_rel)) {
                    notifyHostParameterChanged(15); closed = true;
                }
                // Some MPC skins cache IndexedEnabling despite Automate. One
                // refresh per close batch rebinds it, even with no audio/idle.
                if (closed) requestDisplayUpdate();
                std::this_thread::sleep_for(std::chrono::milliseconds(20));
            }
        });
    }
    bool stopPopupWorker() {
        const bool started = popupWorker.joinable();
        popupWorkerRunning.store(false, std::memory_order_release);
        if (started) popupWorker.join();
        return started;
    }
    void clearPopupNotifications() {
        // Only called with the worker stopped, after a complete state refresh.
        menuClosePending.store(false, std::memory_order_release);
        mixClosePending.store(false, std::memory_order_release);
    }
    void selectFactoryProgram(int program) {
        if (program < 0 || program >= static_cast<int>(programs_.size())) return;
        currentProgram_ = program;
        const auto& values = programs_[static_cast<size_t>(program)].plainValues;
        // Follow the SDK's program loader starting at parameter 1: never
        // write Output, even temporarily while the audio thread is running.
        for (int parameter = 1; parameter < numParams() && parameter < static_cast<int>(values.size()); ++parameter)
            set(parameter, values[static_cast<size_t>(parameter)]);
        stateLoadPending_.store(true, std::memory_order_release);
    }
    void closeOversamplingMenu() {
        if (!getBool(15)) return;
        set(15, 0);
        menuClosePending.store(true, std::memory_order_release);
    }
    void closeMixPopup() {
        if (!getBool(16)) return;
        set(16, 0);
        mixClosePending.store(true, std::memory_order_release);
    }
    void closeUiPopups() { closeOversamplingMenu(); closeMixPopup(); }
    void parameterChanged(int index, float value) override {
        // Parameter setters can run on the audio thread: only queue work here.
        // MPC may reject NeedIdle; popup delivery must not depend on effIdle.
        if (index == 4) closeOversamplingMenu();
        if (index == 15) {
            if (value >= .5f) closeMixPopup();
            else menuClosePending.store(true, std::memory_order_release);
        }
        if (index == 16) {
            mixSelectionPending.store(false, std::memory_order_release);
            mixEditGeneration.fetch_add(1, std::memory_order_release);
            if (value >= .5f) closeOversamplingMenu();
            else mixClosePending.store(true, std::memory_order_release);
        }
        if (index == 6 && getBool(16)) {
            mixEditGeneration.fetch_add(1, std::memory_order_release);
            mixSelectionPending.store(true, std::memory_order_release);
        }
    }
    void startMeterIdle() {
        if (meterIdleRequested || !host_ || !effect_) return;
        meterIdleRequested = true;
        // The skin has no native editor, so effEditIdle is not available.
        // Ask the host for its UI-thread effIdle timer instead. The timer
        // stays alive through silence and suspended audio processing.
        host_(effect_, audioMasterNeedIdle_Deprecated, 0, 0, nullptr, 0);
    }
    void armMetersOnResume() {
        if (meterGeneration.load(std::memory_order_acquire) != 0) meterWakeArmed = true;
    }
    VstIntPtr serviceMeterIdle() {
        const auto generation = meterGeneration.load(std::memory_order_acquire);
        const bool processed = generation != lastMeterGeneration;
        lastMeterGeneration = generation;
        bool quiet = true;
        for (int parameter = 7; parameter < 11; ++parameter)
            quiet = quiet && getNormalised(parameter) == 0;
        // The host's idle timer normally runs every 50 ms. Saturating counts
        // also handle a host that stops process() entirely while silent.
        quietMeterPolls = quiet ? std::min(quietMeterPolls + 1, 60) : 0;
        stoppedMeterPolls = processed ? 0 : std::min(stoppedMeterPolls + 1, 60);
        if (stoppedMeterPolls == 20) {
            clearClipHold.store(true, std::memory_order_release);
            for (int parameter = 7; parameter < 15; ++parameter) if (getNormalised(parameter) != 0) {
                set(parameter, param(parameter).min);
                notifyHostParameterChanged(parameter);
            }
        }
        if (quietMeterPolls == 60 || stoppedMeterPolls == 60) meterWakeArmed = true;
        if (meterWakeArmed && processed && !quiet) {
            meterWakeArmed = false;
            quietMeterPolls = stoppedMeterPolls = 0;
            // Rebind a stale skin once, on the host's idle/UI thread. Never
            // rebuild the page from process() or on every meter tick.
            requestDisplayUpdate();
            for (int parameter = 7; parameter < 15; ++parameter)
                notifyHostParameterChanged(parameter);
        }
        return 1; // Returning zero tells the host to stop the idle timer.
    }
#ifdef FATSTACK_LIMITER_ISLAND
    bool adaptiveGraph=true, pendingAdaptive=true;
#else
    bool adaptiveGraph=false, pendingAdaptive=false;
#endif
    void saveExtraState(std::vector<uint8_t>& out) override {
        out={'F','S','A','C',1,uint8_t(pendingAdaptive)};
    }
    void loadExtraState(const uint8_t* data,size_t size) override {
        if(size==6 && std::memcmp(data,"FSAC",4)==0 && data[4]==1 && data[5]<=1)
            pendingAdaptive=data[5]!=0;
    }
    // Validate complete framing before SDK mutates parameters. SDK does not call
    // loadExtraState for absent/empty extra bytes, so absence is staged here.
    bool stageChunk(const void* raw,VstIntPtr length) {
        if(!raw || length<12)return false;
        const auto* d=static_cast<const uint8_t*>(raw);size_t n=size_t(length),p=4;
        if(std::memcmp(d,"MPCP",4))return false;
        auto u32=[&](uint32_t& v){if(n-p<4)return false;v=0;for(int i=0;i<4;++i)v|=uint32_t(d[p++])<<(8*i);return true;};
        uint32_t v=0,c=0;if(!u32(v)||v<1||v>2||!u32(c))return false;
        for(uint32_t i=0;i<c;++i){if(p>=n)return false;size_t len=d[p++];size_t bytes=len+(v==2?8:4);if(bytes>n-p)return false;p+=bytes;}
        uint32_t extra=0;if(!u32(extra)||extra!=n-p)return false;
        bool next=false;
        if(extra){if(extra!=6||std::memcmp(d+p,"FSAC",4)||d[p+4]!=1||d[p+5]>1)return false;next=d[p+5]!=0;}
        pendingAdaptive=next;return true;
    }
    bool lifecyclePrepared() const { return capacity > 0; }
    void deferSdkPrepare() { sdkPrepareHandled = true; }
    void publicRateNotify(double rate) {
        if (!lifecyclePrepared()) return;
        updateRateConstants(rate);
#ifdef FATSTACK_LIMITER_ISLAND
if(adaptiveGraph) {
        commonCore.publicRateNotify(sampleRate);
        island.rateChanged(sampleRate);
}
#endif
{
        for (auto& engine : engines) engine.publicRateNotify(sampleRate);
}

    }
    void reserveBlock(int maxFrames) {
        const int requested = std::max(512, maxFrames);
        if (requested <= capacity) return;
#ifdef FATSTACK_LIMITER_ISLAND
if(adaptiveGraph) {
        island.reserve(requested);
}
#endif
{
        for (auto& engine : engines) engine.resizeScratch(requested);
}

        for (auto& values : wet) values.resize(static_cast<size_t>(requested));
        for (auto& values : oldWet) values.resize(static_cast<size_t>(requested));
        capacity = requested;
    }
    void prepare(double rate, int maxFrames) override {
        if (lifecyclePrepared()) {
            if (sdkPrepareHandled) sdkPrepareHandled = false;
            else publicRateNotify(rate);
            // Host block changes only grow scratch storage. Engine FIR,
            // delay, dry/wet and compensation histories remain continuous.
            reserveBlock(maxFrames);
            return;
        }
        sampleRate = std::isfinite(rate) ? std::clamp(rate, 8000.0, 384000.0) : 44100;
        capacity = std::max(512, maxFrames);
#ifdef FATSTACK_LIMITER_ISLAND
{
        commonCore.prepare(sampleRate,capacity);
        commonCore.setLimiterObserver(&FatstackLimiterIsland::observe,&island);
        island.prepare(capacity,sampleRate);
}
#endif
{
        for (size_t i = 0; i < engines.size(); ++i) engines[i].prepare(sampleRate, capacity, 1 << i);
}

        for (auto& v : wet) v.resize(static_cast<size_t>(capacity));
        for (auto& v : oldWet) v.resize(static_cast<size_t>(capacity));
        updateRateConstants(sampleRate);
        reset();
    }
    void reset() override {
#ifdef FATSTACK_LIMITER_ISLAND
        adaptiveGraph=pendingAdaptive;
#else
        adaptiveGraph=false;
#endif
        closeUiPopups();
#ifdef FATSTACK_LIMITER_ISLAND
if(adaptiveGraph) {
        commonCore.set(0,0);commonCore.set(1,safe(1));commonCore.set(2,safe(2));commonCore.setNormalised(3,getNormalised(3));commonCore.reset();
        island.reset(std::clamp(static_cast<int>(safe(4)),0,3));
} else
#endif
{
        for (auto& engine : engines) {
            engine.parameters(safe(1), safe(2), getNormalised(3)); engine.reset();
        }
}

        activeMode = previousMode = std::clamp(static_cast<int>(safe(4)), 0, 3);
        transition = 0; dryCursor = 0;
        for (auto& v : dry) v.fill(0);
        meterPeaks.fill(0); inputEnergy = wetEnergy = 0;
        clipFrames.fill(0);
        clearClipHold.store(false, std::memory_order_relaxed);
        for (int parameter = 11; parameter < 15; ++parameter) set(parameter, 0);
        meterUpdateFrames = meterUpdateInterval;
        autoLevel = 1; autoBlend = safe(5); mix = safe(6) * .01; outputLevel = db(safe(0));
    }
    void process(mpc::ProcessContext& context) override {
        if (context.numInputs < 1 || context.numOutputs < 1 || capacity <= 0) return;
        if (clearClipHold.exchange(false, std::memory_order_acq_rel)) {
            clipFrames.fill(0); meterPeaks.fill(0);
        }
        const int desired = std::clamp(static_cast<int>(safe(4)), 0, 3);
        const float fatness = safe(1), color = safe(2), gain = getNormalised(3);
#ifdef FATSTACK_LIMITER_ISLAND
if(adaptiveGraph) {
        commonCore.set(0,0);commonCore.set(1,fatness);commonCore.set(2,color);commonCore.setNormalised(3,gain);
} else
#endif
{
        for (auto& engine : engines) engine.parameters(fatness, color, gain);
        if (desired != activeMode) {
            previousMode = activeMode; activeMode = desired;
            engines[static_cast<size_t>(activeMode)].reset(); transition = transitionLength;
        }
}

        const double targetMix = safe(6) * .01, targetAuto = safe(5), targetOutput = db(safe(0));
        float* mainOutput[2] = {wet[0].data(), wet[1].data()};
        float* priorOutput[2] = {oldWet[0].data(), oldWet[1].data()};
        for (int offset = 0; offset < context.numFrames; offset += capacity) {
            const int count = std::min(capacity, context.numFrames - offset);
#ifdef FATSTACK_LIMITER_ISLAND
if(adaptiveGraph) {
            island.begin(desired);island.bindOffOutput(mainOutput,count);
            // Match the released1x wrapper's finite-input boundary before the
            // core adds its callback-local floor. Reuse prepared scratch only.
            for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n){
                const float sample=context.inputs[ch<context.numInputs?ch:0][offset+n];
                oldWet[std::size_t(ch)][std::size_t(n)]=std::isfinite(sample)?sample:0.f;
            }
            const float* baseInputs[2]={oldWet[0].data(),oldWet[1].data()};
            mpc::ProcessContext baseContext;baseContext.inputs=baseInputs;baseContext.outputs=mainOutput;
            baseContext.numInputs=baseContext.numOutputs=2;baseContext.numFrames=count;
            commonCore.process(baseContext);island.copy(mainOutput,count);
} else
#endif
{
            engines[static_cast<size_t>(activeMode)].render(context.inputs, context.numInputs, offset, count, mainOutput);
            if (transition > 0) engines[static_cast<size_t>(previousMode)].render(context.inputs, context.numInputs, offset, count, priorOutput);
}

            for (int n = 0; n < count; ++n) {
                double input[2], delayed[2], effected[2];
                const double fade = transition > 0 ? 1 - double(transition) / transitionLength : 1;
                for (int channel = 0; channel < 2; ++channel) {
                    input[channel] = context.inputs[channel < context.numInputs ? channel : 0][offset + n];
                    if (!std::isfinite(input[channel])) input[channel] = 0;
                    updateClip(channel, std::abs(input[channel]));
                    dry[static_cast<size_t>(channel)][dryCursor & 63u] = static_cast<float>(input[channel]);
                    delayed[channel] = dry[static_cast<size_t>(channel)][(dryCursor - latency) & 63u];
                    effected[channel] = mainOutput[channel][n];
                    if (transition > 0) effected[channel] = priorOutput[channel][n] * (1 - fade) + effected[channel] * fade;
                    meterPeaks[static_cast<size_t>(channel)] = std::max(std::abs(input[channel]), meterPeaks[static_cast<size_t>(channel)] * meterRelease);
                }
                ++dryCursor; if (transition > 0) --transition;
                const double inputPower = .5 * (delayed[0] * delayed[0] + delayed[1] * delayed[1]);
                const double wetPower = .5 * (effected[0] * effected[0] + effected[1] * effected[1]);
                inputEnergy += energySmooth * (inputPower - inputEnergy);
                wetEnergy += energySmooth * (wetPower - wetEnergy);
                const double desiredAuto = inputEnergy > 1e-12 && wetEnergy > 1e-14
                    ? std::clamp(std::sqrt(inputEnergy / wetEnergy), .0158489319, 3.98107171) : 1;
                autoLevel += smooth * (desiredAuto - autoLevel);
                autoBlend += smooth * (targetAuto - autoBlend);
                mix += smooth * (targetMix - mix);
                outputLevel += smooth * (targetOutput - outputLevel);
                for (int channel = 0; channel < std::min(context.numOutputs, 2); ++channel) {
                    const double compensated = effected[channel] * (1 + autoBlend * (autoLevel - 1));
                    const double value = (delayed[channel] * (1 - mix) + compensated * mix) * outputLevel;
                    // Bound in Double before conversion: dry input plus positive
                    // Output trim can exceed Float even when every input is finite.
                    constexpr double maximum = std::numeric_limits<float>::max();
                    context.outputs[channel][offset + n] = std::isnan(value) ? 0.f
                        : static_cast<float>(std::clamp(value, -maximum, maximum));
                    updateClip(channel + 2, std::abs(context.outputs[channel][offset + n]));
                    meterPeaks[static_cast<size_t>(channel + 2)] = std::max(std::abs(value), meterPeaks[static_cast<size_t>(channel + 2)] * meterRelease);
                }
            }
        }
        for (int i = 0; i < 4; ++i) {
            const auto channel = static_cast<size_t>(i);
            // The level bar follows its release envelope; only the separate
            // clip flag holds for 750 ms. Do not freeze the whole bar at a clip.
            const double peak = meterPeaks[channel];
            set(i + 7, static_cast<float>(20 * std::log10(std::max(peak, 1e-3))));
        }
        for (int i = 0; i < 4; ++i) set(i + 11, clipFrames[static_cast<size_t>(i)] > 0 ? 1.f : 0.f);
        meterGeneration.fetch_add(1, std::memory_order_release);
        // The MPC caches parameter values for its skin. Atomic writes alone
        // become visible only on an incidental host refresh. Publish the four
        // volatile outputs at 30 Hz, independently of the audio block size.
        // Eight bounded host callbacks per tick; meters/clip flags are excluded
        // from automation lanes. No allocation, locks, or I/O here.
        meterUpdateFrames += context.numFrames;
        if (meterUpdateFrames >= meterUpdateInterval) {
            meterUpdateFrames %= meterUpdateInterval;
            for (int i = 7; i < 15; ++i) notifyHostParameterChanged(i);
        }
    }
    bool formatValue(int index, float plain, std::string& result) override {
        char text[48];
        if (index == 0 || index == 3) std::snprintf(text, sizeof text, "%.1f dB", double(plain));
        else if (index == 1 || index == 2 || index == 6) std::snprintf(text, sizeof text, "%.0f %%", double(plain));
        else return false;
        result = text; return true;
    }
private:
    void updateRateConstants(double rate) {
        sampleRate = std::isfinite(rate) ? std::clamp(rate, 8000.0, 384000.0) : 44100;
        smooth = 1 - std::exp(-1 / (.02 * sampleRate));
        // Match average programme level without riding individual drum hits.
        energySmooth = 1 - std::exp(-1 / (1.0 * sampleRate));
        meterRelease = std::exp(-1 / (.3 * sampleRate));
        meterUpdateInterval = std::max(1, static_cast<int>(std::lround(sampleRate / 30)));
        clipHoldSamples = std::max(1, static_cast<int>(std::lround(.75 * sampleRate)));
    }
    void updateClip(int channel, double magnitude) {
        const auto i = static_cast<size_t>(channel);
        auto& hold = clipFrames[i];
        if (magnitude >= 1) {
            hold = clipHoldSamples;
        }
        else if (hold > 0) --hold;
    }
    float safe(int index) const { const float v = get(index); return std::isfinite(v) ? v : param(index).def; }
#ifdef FATSTACK_LIMITER_ISLAND
    FatstackCore commonCore;
    FatstackLimiterIsland island;
#endif
    std::array<Engine, 4> engines;
    std::array<std::vector<float>, 2> wet, oldWet;
    std::array<std::array<float, 64>, 2> dry{};
    std::array<double, 4> meterPeaks{};
    std::array<int, 4> clipFrames{};
    int clipHoldSamples = 33075;
    std::atomic<bool> clearClipHold{false};
    std::atomic<bool> menuClosePending{false};
    std::atomic<bool> mixClosePending{false}, mixSelectionPending{false};
    std::atomic<uint64_t> mixEditGeneration{0};
    std::atomic<bool> popupWorkerRunning{false};
    std::thread popupWorker;
    size_t dryCursor = 0;
    int capacity = 0, activeMode = 0, previousMode = 0, transition = 0;
    bool sdkPrepareHandled = false;
    int meterUpdateFrames = 0, meterUpdateInterval = 1470;
    static_assert(std::atomic<uint32_t>::is_always_lock_free, "Meter generation must be real-time safe");
    std::atomic<uint32_t> meterGeneration{0};
    // Only service/dispatcher callbacks on the host UI thread touch these.
    uint32_t lastMeterGeneration = 0;
    int quietMeterPolls = 0, stoppedMeterPolls = 0;
    bool meterIdleRequested = false, meterWakeArmed = false;
    double sampleRate = 44100, smooth = .001, energySmooth = .0001, meterRelease = .999;
    double inputEnergy = 0, wetEnergy = 0, autoLevel = 1, autoBlend = 1, mix = 1, outputLevel = 1;
};

// Old MPCP v2 states contain both dB and normalized Gain. The SDK's ordinary
// near-zero tolerance can retain an old-range normalized word after widening
// the range. Recognize that old mapping exactly and repair only this control.
// This parser observes bytes only; the SDK remains the state loader.
namespace fatstackState {
struct GainRepair { bool apply = false; float plain = 0; };

float unfusedGainPlain(float span, float normalised) {
    volatile float product = span * normalised;
    return product - span * .5f;
}

GainRepair legacyGainRepair(const void* data, VstIntPtr size) {
    GainRepair result;
    if (!data || size < 12) return result;
    const auto* bytes = static_cast<const uint8_t*>(data);
    const auto length = static_cast<size_t>(size);
    if (std::memcmp(bytes, "MPCP", 4) != 0) return result;
    size_t cursor = 4;
    auto readU32 = [&](uint32_t& word) {
        if (length - cursor < 4) return false;
        word = 0;
        for (int i = 0; i < 4; ++i) word |= uint32_t(bytes[cursor++]) << (8 * i);
        return true;
    };
    uint32_t version = 0, count = 0;
    if (!readU32(version) || version != 2 || !readU32(count)
        || count > (length - cursor) / 9) return {};
    for (uint32_t parameter = 0; parameter < count; ++parameter) {
        if (cursor == length) return {};
        const auto idLength = static_cast<size_t>(bytes[cursor++]);
        if (idLength > length - cursor) return {};
        const bool gain = idLength == 4 && std::memcmp(bytes + cursor, "gain", 4) == 0;
        cursor += idLength;
        uint32_t plainWord = 0, normalisedWord = 0;
        if (!readU32(plainWord) || !readU32(normalisedWord)) return {};
        if (!gain) continue;
        // The SDK processes duplicate IDs in order. Every later Gain entry,
        // including an invalid/nonfinite one, cancels any earlier repair.
        result = {};
        float plain = 0, normalised = 0;
        std::memcpy(&plain, &plainWord, sizeof plain);
        std::memcpy(&normalised, &normalisedWord, sizeof normalised);
        if (!std::isfinite(plain) || !std::isfinite(normalised)
            || normalised < 0.f || normalised > 1.f) continue;
        const bool oldMapping = plain == std::fma(48.f, normalised, -24.f)
            || plain == unfusedGainPlain(48.f, normalised);
        const bool newMapping = plain == fatstackParameters::gainPlain(normalised)
            || plain == unfusedGainPlain(72.f, normalised);
        if (oldMapping && !newMapping) result = {true, plain};
    }
    uint32_t extraLength = 0;
    if (!readU32(extraLength) || extraLength > length - cursor) return {};
    return result;
}
} // namespace fatstackState

namespace {
VstIntPtr fatstackSkinDispatcher(AEffect* effect, VstInt32 opcode, VstInt32 index,
                                VstIntPtr value, void* data, float option) {
    auto* plugin = mpc::detail::self(effect);
    auto* skin = static_cast<FatstackSkin*>(plugin);
    if (skin && opcode == effClose) {
        skin->stopPopupWorker(); // Join before the SDK destroys effect/params.
        return mpc::detail::dispatcher(effect, opcode, index, value, data, option);
    }
    if (opcode == effIdle_Deprecated && plugin)
        return skin->serviceMeterIdle();
    if (skin && skin->lifecyclePrepared()) {
        if (opcode == effSetSampleRate) {
            skin->publicRateNotify(option);
            skin->deferSdkPrepare();
        } else if (opcode == effSetBlockSize) {
            // The host calls this outside process(): grow scratch here so the
            // deferred SDK prepare on the next audio callback does not allocate.
            skin->reserveBlock(static_cast<int>(value));
            skin->deferSdkPrepare();
        }
        if (opcode == effMainsChanged && value != 0) {
            skin->armMetersOnResume();
            return 0; // Repeated mains-on must not invoke the SDK's full reset.
        }
    }
    if(skin && opcode==effSetChunk && !skin->stageChunk(data,value))return 0;
    const bool validProgram = plugin && value >= 0 && value < plugin->numPrograms();
    // Prevent background refreshes from exposing partially restored controls.
    const bool restoring = skin && (opcode == effSetChunk || (opcode == effSetProgram && validProgram));
    const bool restartWorker = restoring && skin->stopPopupWorker();
    const auto legacyGain = opcode == effSetChunk
        ? fatstackState::legacyGainRepair(data, value) : fatstackState::GainRepair{};
    VstIntPtr result = 0;
    if (opcode == effSetProgram) {
        if (validProgram) static_cast<FatstackSkin*>(plugin)->selectFactoryProgram(static_cast<int>(value));
    } else {
        result = mpc::detail::dispatcher(effect, opcode, index, value, data, option);
    }
    if (plugin && opcode == effSetChunk && result != 0 && legacyGain.apply)
        plugin->setNormalised(3, fatstackParameters::gainNormalised(legacyGain.plain));
    if (skin && opcode == effOpen) { skin->startMeterIdle(); skin->startPopupWorker(); }
    if (plugin && ((opcode == effMainsChanged && value != 0) || opcode == effStartProcess))
        static_cast<FatstackSkin*>(plugin)->armMetersOnResume();
    // The SDK loads programs/chunks internally without refreshing cached host
    // controls. Publish all seven values only after the whole state has loaded.
    // These lifecycle calls run on the host/UI thread, outside audio process().
    if (opcode == effSetProgram || (opcode == effSetChunk && result != 0)) {
        if (plugin && (opcode != effSetProgram || validProgram)) {
            // Popup visibility is transient; never reopen a saved menu on load.
            static_cast<FatstackSkin*>(plugin)->closeUiPopups();
            for (int parameter = 0; parameter < 7; ++parameter)
                plugin->notifyHostParameterChanged(parameter);
            plugin->requestDisplayUpdate();
            skin->clearPopupNotifications();
        }
    }
    if (restartWorker) skin->startPopupWorker();
    return result;
}
}

// Keep the SDK's ABI and exported entry names; customize only this plugin's
// dispatcher so the shared SDK and the independently evolving core stay intact.
#undef MPC_PLUGIN_ENTRY_BODY
#define MPC_PLUGIN_ENTRY_BODY(PluginClass) \
    { \
        if (host && host(nullptr, audioMasterVersion, 0, 0, nullptr, 0) == 0) return nullptr; \
        auto* effect = mpc::detail::createEffect(new PluginClass(), host); \
        if (effect) effect->dispatcher = &fatstackSkinDispatcher; \
        return effect; \
    }
MPC_PLUGIN_ENTRY(FatstackSkin)


#ifdef FATSTACK_FIR_BENCHMARK
extern "C" __attribute__((visibility("default"))) std::size_t FatstackFIRStorageBytes(AEffect* effect) {
    auto* plugin=static_cast<FatstackSkin*>(mpc::detail::self(effect));
    return plugin?plugin->benchmarkFirScratchBytes():0;
}
#endif

#ifdef FATSTACK_LIMITER_ISLAND
extern "C" __attribute__((visibility("default"))) void FatstackIslandCounters(AEffect* effect,std::uint64_t* values) {
    auto* plugin=static_cast<FatstackSkin*>(mpc::detail::self(effect));
    if(plugin&&values)plugin->copyIslandCounters(values);
}
#endif
