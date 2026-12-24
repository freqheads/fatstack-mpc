# Worker 042: subnormal-safe witness classification

Implemented an additive private DSP Lab C++17 proposal plus runnable probe and
API contract. No production/shared files changed. The header classifies raw
binary32 encodings without FP comparisons; subnormals, negative zero, infinities
and NaNs always select fallback. Positive zero and bounded normal values are
only candidates, never independent permission to skip downstream DSP.

Both contraction-off and native-default builds pass 59 checks over 16 raw words:
5 candidates and 11 fallbacks. Actual ARM64 process FPCR=0; smallest subnormal
multiplied by two retains bits 2, and minimum normal times half retains bits
4194304. No FP controls changed. An environment/arithmetic policy mismatch or
unknown environment rejects the candidate. The x86 MXCSR FTZ/DAZ implementation
is present but unexecuted. Changing FP environment is not claimed transparent.

Run `python3 experiments/oversampling-efficiency-round4/agents/042/run.py` from
the repository. Exact compiler/execution argv, source/binary/output hashes,
retained failures and scalar evidence are in `result.json`; the source lock is
written before retained rerun outputs. `private-dsp-lab.patch` adds the standalone
header/API contract. Native default does not mean actual SDK-default execution.
No CPU timing, audio corpus, full-plugin preservation, MPC or listening claims.
Initial build failed on missing libc++ headers; the retained recipe supplies the
SDK include explicitly. No background jobs remain.
