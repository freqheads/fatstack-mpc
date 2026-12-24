# Worker040: retained nonlinear phase contributions

Preservation experiment, declared before renders. Keep original FIR coefficients, 32-frame delay and scaled tanh; approximate selected high-rate nonlinear outputs by their linear input only when the phase-specific decimator contribution budget permits. Unlike039, no next-sample lookahead or endpoint tanh evaluations are needed.

For span s=1-k>0, delta=max(0,|x|-k), the real softClip residual satisfies |f(x)-x| <= min(delta,delta^3/(3s^2)). This follows from z-tanh(z) <= min(z,z^3/3). Each decimator tap-index residue class p has absolute norm Lp. Uniform residual eligibility within class p at epsilon/(F*gain*Lp) bounds the sum of all skipped real contributions by epsilon per output, including startup/tails, independent of which samples are skipped. Full absolute FIR propagation provides a tighter observed bound.

Finite Float/libm evaluation is a separate limitation: a conservative primitive allowance is included; no universal libm theorem is claimed. Original full records, negative blind-phase control, all failures retained. No CPU, SDK, device or hearing claims. Isolated mono numerical diagnostics, duplicated only for existing stereo metric API. Full wrapper and gain/knee automation not integrated.
