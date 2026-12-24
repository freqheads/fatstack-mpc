# SplitHistory proposal

`SplitHistory<Signal,Value,Control,Gain,Channels,N>` transports caller-owned frame fields in separate arrays. `N` is a positive power of two. `store(uint64_t,Record)` overwrites the wrapped slot; `signal`, `value`, `control`, `gain`, `flags` and `load` read that slot. Channel indices must be less than Channels. Caller owns age/epoch validity; unsigned subtraction deliberately wraps like the previous power-of-two ring. No guarantee exists for stale slots beyond caller retention.

No arithmetic, normalization or Float conversion occurs. Numeric types must be simple nonthrowing scalar values. `reset(initial)` writes every slot using explicit caller defaults, including startup padding; default construction alone only zero-initializes arrays. Flags are an opaque eight-bit mask: Fatstack supplies active bit0 and post bit1, preserving native-only conditional postgain. Real FIR output still requires unconditional fixed postgain outside this transport.

Storage belongs to the instance. There is no allocation, lock, external ownership, error recovery, pointer handoff or added sample delay. Access references expire at destruction and may change on reset/store. Methods are single-threaded and noexcept; capacity/channel preconditions are the caller's responsibility. This layout changes access locality and metadata storage, not routing, coefficients or evaluation order. A smaller sizeof is not a CPU measurement.

Example: instantiate `SplitHistory<double,float,float,double,2,128> h;`, create `Record r; r.control=.9f; r.gain=1; h.reset(r); h.store(0,r); auto frame=h.load(0);`. Whole-consumer integration and package installation remain separate gates.
