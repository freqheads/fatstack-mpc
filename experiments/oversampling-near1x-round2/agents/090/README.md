# Route delay observation

Run `run.py` with the pinned experiment interpreter. It builds two Fatstack-specific
instrumentation executables against the actual integrated CMSIS LUT and worker043
SIMD sources, using their retained compiler recipe/vendor objects. No source or
shared checkout changes occur. There is no new reusable infrastructure: DSP Lab
provides provenance, reports and host transport; existing Fatstack ABI adapters
provide SDK mappings.

Twenty-four direct island records cover blocks 1/37/64, all initial ceilings,
cold impulses, impulses after linear eligibility, unsafe hot promotion, and an
explicit ceiling change. The 96 isolated impulses peak exactly 32 samples later.
The records collectively observe route IDs 0–6 with zero ceiling violations.
The direct observer injects unit gain and known legacy sample metadata. It tests
the actual resampling mechanisms without the upstream compressor/filter phase.
Eight full SDK records independently assert `initialDelay == 32`; all sixteen
cold/settled small impulse peaks occur at delay 32 with neutral controls.
Complete SDK outputs are retained under `/private/tmp/fatstack-r2-090/` and hashed.

This is peak/group-delay evidence. FIR precursor onset is earlier than 32; do not
call the first nonzero output frame the declared latency. The 128-frame long
reference has a different analytical comparison delay: padding the product by 96
frames for that comparison does not alter product latency. Neither isolated
impulse alignment nor equality between two immediate handovers establishes
absence of a driven switching artifact. Worker064 covers a distinct handover
experiment; its evidence cannot turn this latency test into a listening oracle.

Native Apple ARM64 only. No CPU clocks, device execution, hardware installation,
or listening acceptance occurred. Scalar summaries and hashes are retained;
no binary/audio/dense sample array belongs in Git.
