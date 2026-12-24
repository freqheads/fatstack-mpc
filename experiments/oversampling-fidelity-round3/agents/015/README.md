# Worker015: rejected prewarped frequency-sampling FIRs

Three frozen tangent-prewarped raised-cosine targets were inverse frequency sampled with257 taps per side at8x, preserving32 base frames of delay. This differs from a Blackman cutoff sweep. All three fail response gates, and17/45 complete startup/stereo/tail records have greater reference error than1x. Passband errors span0.0676–0.5711dB; stopband maxima are−34.19 to−24.54dB against−75dB. The old24k stopband failures remain.

The fullband seeded-noise cases and18/20/22/24k tones at three amplitudes use the prior010 comparison protocol and retained input hashes. The reference is a long clipper projection with declared analytical delay padding; raw unpadded results and reference convergence are retained. This is Float32 coefficient/Float64 offline clipper-only evidence, not complete-plugin or listening validation.

The private DSP Lab API, behavioral contract, usage/reference links and tests are in dsp-lab.patch. Two contract tests pass; full suite failed18 tests and errored7 of124 (6 skips), including C++ standard-header discovery failures; full output is retained in suite.log with hash and names in result.json. No baseline attribution is claimed. Package build was attempted but the isolated release interpreter lacks setuptools; the coordinator requested no further package expansion for this rejected design. No production, pin, SDK, device, Git or timing work occurred.

Run the command in result.json with the private staged DSP Lab tree at /private/tmp/fatstack-r3-015/dsp-lab. Coefficients and dense records remain under that temporary directory; scalar results and hashes are retained here.
