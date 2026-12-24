# Serial native CPU comparisons

Each value is the median of the retained alternating pairs for the whole processing callback.
A ratio of 1.00 uses the same process CPU as the stated baseline. These are
macOS measurements, not MPC CPU-meter percentages or listening acceptance.

All candidates request an 8× ceiling; they are private limiter-only prototypes.
The first baseline includes island/history overhead. Released 1× is reported separately.

## Versus 1x, 128-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 1.613× | 3.246× | 3.363× | 2.589× |
| fused65 | 1.242× | 3.286× | 3.365× | 2.323× |
| fused_cached | 1.243× | 3.275× | 3.324× | 2.324× |
| pruned57 | 1.229× | 3.226× | 3.356× | 2.305× |
| symmetric65 | 1.236× | 3.264× | 3.375× | 2.315× |
| symmetric_f32 | 1.211× | 3.228× | 3.414× | 2.288× |

## Versus 1x, 511-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 1.611× | 3.352× | 3.396× | 2.606× |
| fused65 | 1.302× | 3.307× | 3.415× | 2.357× |
| fused_cached | 1.244× | 3.236× | 3.405× | 2.326× |
| pruned57 | 1.233× | 3.260× | 3.421× | 2.330× |
| symmetric65 | 1.237× | 3.301× | 3.444× | 2.348× |
| symmetric_f32 | 1.222× | 3.313× | 3.389× | 2.310× |

## Versus released1x, 128-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 1.619× | 3.351× | 3.438× | 2.664× |
| fused65 | 1.275× | 3.340× | 3.422× | 2.366× |
| fused_cached | 1.266× | 3.337× | 3.432× | 2.339× |
| pruned57 | 1.259× | 3.379× | 3.375× | 2.353× |
| symmetric65 | 1.262× | 3.365× | 3.426× | 2.373× |
| symmetric_f32 | 1.254× | 3.330× | 3.479× | 2.374× |

## Versus released1x, 511-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 1.614× | 3.349× | 3.492× | 2.665× |
| fused65 | 1.303× | 3.358× | 3.509× | 2.415× |
| fused_cached | 1.263× | 3.362× | 3.464× | 2.408× |
| pruned57 | 1.257× | 3.389× | 3.490× | 2.387× |
| symmetric65 | 1.269× | 3.452× | 3.452× | 2.419× |
| symmetric_f32 | 1.257× | 3.338× | 3.452× | 2.374× |

## Versus 2x, 128-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 1.005× | 2.064× | 1.984× | 1.504× |
| fused65 | 0.811× | 2.059× | 2.012× | 1.346× |
| fused_cached | 0.804× | 2.069× | 1.994× | 1.347× |
| pruned57 | 0.804× | 2.051× | 1.988× | 1.342× |
| symmetric65 | 0.802× | 2.037× | 2.004× | 1.354× |
| symmetric_f32 | 0.787× | 2.058× | 2.012× | 1.341× |

## Versus 2x, 511-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 0.994× | 2.050× | 1.998× | 1.501× |
| fused65 | 0.806× | 2.066× | 2.017× | 1.357× |
| fused_cached | 0.799× | 2.036× | 1.983× | 1.341× |
| pruned57 | 0.797× | 2.057× | 2.014× | 1.352× |
| symmetric65 | 0.800× | 2.061× | 1.995× | 1.356× |
| symmetric_f32 | 0.793× | 2.071× | 2.014× | 1.352× |

## Versus 4x, 128-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 0.759× | 1.546× | 1.502× | 1.067× |
| fused65 | 0.599× | 1.531× | 1.504× | 0.959× |
| fused_cached | 0.608× | 1.551× | 1.512× | 0.944× |
| pruned57 | 0.590× | 1.531× | 1.517× | 0.950× |
| symmetric65 | 0.602× | 1.526× | 1.511× | 0.955× |
| symmetric_f32 | 0.570× | 1.535× | 1.505× | 0.948× |

## Versus 4x, 511-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 0.759× | 1.547× | 1.531× | 1.068× |
| fused65 | 0.598× | 1.537× | 1.494× | 0.959× |
| fused_cached | 0.583× | 1.523× | 1.512× | 0.958× |
| pruned57 | 0.591× | 1.557× | 1.511× | 0.956× |
| symmetric65 | 0.591× | 1.545× | 1.502× | 0.960× |
| symmetric_f32 | 0.580× | 1.546× | 1.523× | 0.952× |

## Versus 8x, 128-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 0.489× | 1.028× | 1.016× | 0.665× |
| fused65 | 0.393× | 1.000× | 1.000× | 0.592× |
| fused_cached | 0.381× | 1.004× | 1.004× | 0.598× |
| pruned57 | 0.378× | 1.006× | 1.008× | 0.594× |
| symmetric65 | 0.385× | 1.019× | 1.009× | 0.600× |
| symmetric_f32 | 0.381× | 0.997× | 1.009× | 0.591× |

## Versus 8x, 511-frame callbacks

| Candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| current_auto | 0.488× | 1.000× | 1.005× | 0.662× |
| fused65 | 0.393× | 1.008× | 1.009× | 0.592× |
| fused_cached | 0.382× | 1.001× | 1.000× | 0.595× |
| pruned57 | 0.386× | 1.007× | 1.009× | 0.591× |
| symmetric65 | 0.386× | 1.008× | 1.006× | 0.597× |
| symmetric_f32 | 0.384× | 1.020× | 1.008× | 0.592× |

Raw individual pairs, timing distributions, load snapshots and commands remain
in [the retained CPU record](results/candidate-cpu.json). Candidate quality and
64×/128× reference convergence are in [the matching-input record](results/candidate-quality.json).
