# Requested heap accounting

This recipe reuses the private DSP Lab `RequestedAllocationTracker<32768>` API,
without a new generic implementation. Its retained upstream proposal is
`allocation-tracker-dsp-lab.patch`; API/contracts remain inside the private
DSP Lab stage. The ledger records requested C++ new/delete bytes, not actual
allocator sizes or total memory. It is single-threaded, allocation-free and
rejects null/duplicate/overflow/capacity errors. All tracked allocations must
be released. Ledger contracts run before accepting the report.

`run.py` copies the exact integrated CMSIS/LUT source and frozen production
wrapper into isolated stages, exposes capacity members for inspection, and
uses the integrated recorded compiler recipe, preserving production Float/FMA
flags and CMSIS objects. The legacy graph disables only experimental macros.
A baseline snapshot precedes each construction; deletion must restore it.
Repeated preparation and smaller reserve must allocate nothing. Growth reaches
4096 and remains retained. 600 preallocated stereo callbacks per configuration
include quiet→hot input and factor changes; zero tracked allocation is asserted.
This does not prove every path, internal CMSIS accumulator, sound fidelity,
actual hardware memory, direct C malloc, or real-time execution guarantees.

Reproduce with the campaign interpreter:
`python experiments/oversampling-near1x-round2/agents/088/run.py`.
Dependencies are recorded source stages in resources.json and existing private
DSP Lab proposals. No SDK or shared source changes are made.
