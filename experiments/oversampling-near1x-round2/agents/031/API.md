Private DSP Lab proposal: adaaFirst(x,previous,integral,curve), double samples;
finite x/previous and differentiable supplied primitive, stateless helper owning
no storage/allocation. Caller stores previous and resets to0. Stable midpoint
fallback when relative delta<=1e-7 avoids division cancellation; explicit policy
is approximate, not exact production Float integration. Adds half sample linear
delay at invocation rate. logCoshStable uses abs/log1p/exp and handles large finite
magnitudes without exp overflow. Fatstack scaled-tanh primitive/topology stays in
adapter.cpp. Not qualified for time-varying knee, nonfinite input or deployment.
