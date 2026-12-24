# Worker 009: redesigned multistage FIR falsification

Rejected under the frozen PLAN.json. The 57/13/9-tap Remez design spends more
of the 32-frame latency budget at the critical first stage than prior020,
and uses broad later-stage transitions rather than repeating its halfbands.
The first stage remains the bottleneck: 0.123 dB passband and -63.0 dB stopband;
combined round-trip deviation is 0.296 dB. Individual passband checks prevent
the product-only drive compensation failure seen by worker006.

Complete stereo offline clipper records improve hot tones versus1x against
the long reference, while worsening the linear tone and transient record.
Raw errors and separate analytical delays, all scalar results, source/input
hashes and limitations are in result.json. No promotion or full-plugin, CPU,
listening or MPC qualification follows.

The runnable command is retained in result.json. Generic offline composition
is staged privately in DSP Lab with API/ownership/error/latency contracts and
a replayable patch. Coefficients and complete dense records stay in the local
temporary artifact directory. No shared checkout or production edits.
