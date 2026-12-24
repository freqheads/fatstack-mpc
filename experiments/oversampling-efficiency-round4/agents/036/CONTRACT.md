# LinearCrossfadeClock private proposal

`LinearCrossfadeClock(uint32_t duration=512)` stores an allocation-free frame clock. Zero constructor duration selects512; callers must declare a positive duration. `begin()` starts atremaining=duration only when idle and otherwise returnsfalse without mutation. `reset()` immediately cancels. `mix<T>(previous,current)` reads but never advances. Call `advanceFrame()` exactly once AFTER every channel of the frame, regardless of callback boundaries. Channels and state must be owned by one audio thread. No allocation, locking, exceptions or external ownership occurs.

Arithmetic is exactly `remaining ? T(previous*(1-fade)+current*fade) : current`, with `fade=remaining ? 1-double(remaining)/duration : 1`. ForFloat512, firstfadeframe usesweight0 but still evaluates both terms: do not shortcut NaN/Inf or signedzero behavior. Lastactiveframe uses511/512; only the followingidleframe returnscurrent directly. No FMA, denormal or compiler-policy change is requested. This clock adds no sample delay beyond the caller's supplied routes; the512-frame fade is not lookahead latency.

`state()` snapshots duration and remaining. `restore()` accepts only matchingduration andremaining<=duration; failures leave state unchanged. Snapshot transport does not include route IDs, FIR histories, gains or external ownership. Those MUST be preserved by the caller. Restoring a clock alone cannot qualify a plugin handover or state compatibility. Clock access is not thread safe.

The runnable example/probe uses actual stereo delay rings viaexisting `exchangeDelay`, both policies, callbacks1/37/128/511, reset and safetycancel events, snapshot transport and endpoint negatives. Fullwrapper/CMSIS/hardware/CPU/fidelity remain outside scope.
