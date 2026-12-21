// Before/after refactor oracle: compile this against each source tree.
// Canonical core; full skin parity/oversampling are covered by existing checks.
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include <Fatstack.cpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
template <class T> void emit(T value) {
    if (!std::isfinite(double(value)))
        std::abort();
    std::fwrite(&value, sizeof(value), 1, stdout);
}

int main() {
    for (double rate : {8000., 44100., 48000., 96000., 192000.})
        for (int block : {1, 37, 128, 511}) {
            Fatstack dsp;
            dsp.prepare(rate, block);
            emit(rate);
            emit(block);
            std::array<float, 512> l{}, r{}, ol{}, orr{};
            const float *in[]{l.data(), r.data()};
            float *out[]{ol.data(), orr.data()};
            mpc::ProcessContext context;
            context.inputs = in;
            context.outputs = out;
            context.numInputs = context.numOutputs = 2;
            for (int epoch = 0; epoch < 5; ++epoch) {
                dsp.set(0, epoch == 2 ? -9.f : 0.f);
                dsp.set(1, float(epoch * 24));
                dsp.set(2, float((4 - epoch) * 23));
                dsp.set(3, epoch == 3 ? 18.f : 0.f);
                if (epoch == 3)
                    dsp.reset();
                for (int at = 0; at < 12000; at += block) {
                    int n = std::min(block, 12000 - at);
                    context.numFrames = n;
                    for (int j = 0; j < n; ++j) {
                        double t = (at + j) / rate;
                        l[j] = epoch == 4
                                   ? 0.f
                                   : float(.31 * std::sin(691.15 * t) + .11 * std::sin(6264.3 * t));
                        r[j] = epoch == 4 ? 0.f : float(.23 * std::cos(1087.4 * t));
                        if (at + j == 7)
                            l[j] += .8f;
                    }
                    dsp.process(context);
                    for (int j = 0; j < n; ++j) {
                        emit(ol[j]);
                        emit(orr[j]);
                    }
                }
            }
        }
}
