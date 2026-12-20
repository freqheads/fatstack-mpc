# Long-idle control-wake correction

After a stage has been quiet for at least one second, changing Fatness immediately before audio returns could produce a large transient because main continued smoothing makeup and threshold from their old values. The corrected stage wakes at the current targets, then performs the usual per-sample update, matching the measured reference behavior. Gain follows the same own-stage wake rule. Active processing keeps its existing smoothing and audio arithmetic.

The implementation adds sleeping-time accounting and moves the existing Gain/makeup/threshold updates to the stages that consume them. It adds no replay, fitted gain, transport delay, parameter-range change or new control. The MPC core is regenerated through the unchanged synchronization tool. UI, presets, plugin identities,17 wrapper parameters,1x default and32-frame wrapper delay are retained. Source version identifiers are unchanged; this is a development correction, not a release.

Validation passes all114 prior complete-record peak/RMS nonregression gates;112 outputs remain bitwise identical and two affected recordings improve. A fresh12-condition44.1/48/96kHz panel improves every long-idle target's full peak and RMS by more than99.996%, with six continuous controls bitwise unchanged. Both freshly built actual macOS VST3s pass the same fresh comparison directly against the reference. No fitted gain, alignment, normalization or trimming enters primary scores.

ASan/UBSan and48 additional long-idle functional conditions pass. All six MPC wrapper suites pass;2,293,095 standard parity comparisons and12 dedicated long-idle conditions match the raw core exactly after its declared delay. All1,120 candidate SDK VST2 ABI callbacks meet their frame/rate deadlines at44.1–384kHz and32/128-frame blocks; all20 declared headroom gates pass. These are bounded native ARM Mac observations, not MPC hardware timing.

The desktop compatibility validator's expected display name is corrected from the stale uppercase `FATSTACK` to CMake's existing `Fatstack`. The previous assertion also failed on unchanged main; both baseline/candidate pass all remaining checks with this one-line test correction. Product identity is unchanged.

Native-model and actual JUCE output words differ by up to5.96e-8FS on the fresh panel, so exact desktop/native equality is not claimed. Other Color, dynamics, short-silence and off-anchor-rate discrepancies remain. No device installation, cross-architecture release qualification or full sonic-identity claim follows.

[Five-agent results and complete validation evidence](README.md) include every rejected model, raw score, source freeze, patch, retained-artifact hash, CPU observation and limitation. Generated recordings, arrays and plugin binaries remain local.
