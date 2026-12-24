# Worker077: 44.1 kHz directional response falsification

The physical-edge plan improves the 20 kHz probe but worsens the 18.375 kHz
probe. With the unchanged unconditional −0.1 dB postgain, the corrected CMSIS
coefficient pair is approximately −0.1185/−2.3395 dB at18.375/20 kHz; the physical
plan is approximately −0.1535/−0.8992 dB. This holds at2×/4×/8×. Complex error
against unit gain with the analytical32-frame delay improves about7.61 dB at
20 kHz and worsens about2.23 dB at18.375 kHz. No delay/gain fitting occurs.

The private DSP Lab designer independently reproduces worker043's archived
44.1 kHz coefficients exactly after Float32 quantization. Direct complex128
finite sums cross-check maintained SciPy freqz to less than1e−12. The new
shared response/error API lives in the actual private DSP Lab tree at
/private/tmp/fatstack-r4-077/dsp-lab, with API prose and four passing behavioral
checks. dsp-lab.patch reconstructs these additions; designer-dependency.patch
retains the exact pre-existing private designer dependency used by043.

Identity/mute/0.75-attenuation controls expose reference dependence. At8×,
RMS complex errors across the two probes against delayed unity are0,
1,0.25,0.16724 and0.07063 for identity, mute, attenuation, corrected baseline
and physical plan respectively. Identity therefore wins this narrow measure
while providing no antialiasing. Against the corrected baseline itself,
the physical plan incurs0.09747 error while the baseline is exactly zero.
Magnitude improvement and preservation are different objectives; neither
establishes alias rejection or nonlinear whole-plugin fidelity. Every scalar,
complex response, reference control and error is retained in result.json.

Prior043 isolated engineering-gate failures and046 multistage failures remain;
no threshold is relaxed. This is Float64/complex128 analysis of Float32
coefficients, not execution of CMSIS. H(f)² describes the direct fundamental
baseband pair and omits interpolation images folded by decimation. No complete
stereo startup/automation/reset/tail capture, clipper/full-chain oracle, CPU,
listening, ARM or MPC claim is made. Known8 kHz Color and44.1 kHz startup faults
are untouched. No audio or dense arrays were retained, and no jobs remain.

Reproduce using the exact command in result.json. The private stage currently
contains copied input headers and043 coefficient archive; owned copies survive
here as GuardbandCoefficients.h and physical-coefficients.json. Reconstruct by
copying the resource DSP Lab checkout to the private stage and applying the two
patches with `patch -p1` from that DSP Lab directory, then copying the two input
files to /private/tmp/fatstack-r4-077/. Source/input hashes are in PLAN.json;
patch/artifact hashes and the four-test command are in result.json. No shared
checkout, production source, pin, Git state, device or clock was modified.
