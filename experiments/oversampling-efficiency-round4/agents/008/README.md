# Configure-time state compatibility tokens

The private DSP Lab derivative interns exact immutable configuration plans at configuration time. Signal-state copying then compares live plan identity instead of scanning coefficients. It uses no hash, so equal coefficient sums or hypothetical hash collisions cannot authorize incompatible copies.

Both native compiler policies pass 64 checks and 480 exact next-output words each using actual CMSIS FIR and decimator objects. Negative controls cover coefficient permutations, signed zero, different capacity/stride, expanding reserve and reset. Two unconfigured kernels deliberately fail closed instead of accepting an empty copy.

The actual compiled header and contract live in `/private/tmp/fatstack-r4-008/dsp-lab`; retained patches and snapshots are here. `python3 experiments/oversampling-efficiency-round4/agents/008/run.py` rebuilds and runs the bounded probe. Attempt 1 is retained; the final derivative clears compatibility identity before throwing mutations. No sample arithmetic changed.

This is a kernel proposal, not full-consumer or CPU qualification. No timing, ARM execution, wheel-only closure, allocation-fault injection or Polyphase composition comparison was performed. Configure-time mutex, allocation and duplicated plan coefficients have costs. Existing plugin fidelity/sample-rate limits remain. No production, state schema, gain, latency or parameter changes were made.
