# Automation-aware approximation intervals

The actual normalized tanh argument is `(abs(x)-knee)/(1-knee)` above the knee.
Changing knee changes both numerator and denominator. A previously safe knee,
or a Color-only decision, cannot certify the subsequent phase samples.

This isolated native test uses the actual 001 Float interpolator and production
Float softClip arithmetic, including explicit FMA. It preserves the original
phase interpolation expression and does not repeat the root's knee hoist.
Inputs include both channels of worker085's complete automated FatstackCore
observer capture, synthetic smooth/abrupt knee changes, and a near-domain case.
No samples, startup or tails are dropped and no fitting is used.

All 18 records have zero observed argument-bound or eligible-domain violations.
The stale-first-knee negative control leaves the Taylor domain 761 times and
reaches 0.0115888 output error. Eligible approximation error is at most one
Float ULP near unity (5.96046e-8) in these observations. These are isolated
curve measurements, not whole-wrapper engineering screens or hearing thresholds.

Run with the pinned environment:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/051/run.py
```

The private DSP Lab patch contains the generic interval API and 723,600 native
contract points; normal and ASan/UBSan builds pass. Binary and dense complete
records stay under `/private/tmp/fatstack-r2-051`. Worker001's private FIR proposal
and worker085's retained local captures are required dependencies. Source pin
publication/package integration and universal platform/libm proof remain open.
This computes actual high-rate extrema and renders the exact comparison too;
no cheap route, wrapper integration or CPU saving is established.
