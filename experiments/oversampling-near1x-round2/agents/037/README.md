# Worker037: quarter-range Float tanh

Run with the pinned DSP Lab interpreter:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/037/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/037/qualify.py
```

Private DSP Lab API reduces the argument by four, evaluates Pade7/6 and applies two explicit-FMA double-angle reconstructions. Tiny/subnormal signed inputs pass through. Magnitudes at least10 return signed1; native platform qualification from010/016 is not portable libm/ARM32 certification. NaN propagates and Inf returns signed1. There is no stdtanh fallback in the new primitive. Existing core/legacy stdtanh remains untouched. Shared API/contracts and reconstructing patch accompany thin island mapping.

All16full-wrapper fixed records versus001,12oversampled records versus original double, and4Auto8 records pass unchanged screens. Allfour1x records exact. One-million signed primitive samples show maximum1.78814e-7 error;27directed and996107finite random-bit cases pass ASAN/UBSAN. These are native bounded engineering results, not formal all-domain proof, audibility, quality-over1x, or CPU gain. Auto uses old2/8controller; not the integrated049ceilings/state graph. Root must compose and time complete callbacks serially. No NEON SIMD implementation or hardware result claimed.
