The following ranges span the paired medians at 128/511-frame callbacks. Each case uses four alternating pairs. A ratio of 1.00 is actual released 1× CPU; these are native Mac measurements.

| Input | Long hold, 8× ceiling | Support hold, 8× ceiling |
| --- | ---: | ---: |
| Quiet bass | 1.81–1.85× | 1.78–1.84× |
| Driven transients | 2.04–2.05× | 1.97–2.00× |
| Quiet to hot | 2.02–2.03× | 1.98–2.01× |
| Silence and wake | 1.62–1.62× | 1.56–1.56× |
| Mono driven | 1.63–1.81× | 1.68–1.97× |

The narrower prepacked-call measurements agree on the main limitation: support-hold driven 8× costs 1.97–1.99× released 1×; quiet bass costs 1.78–1.88×. They are a separate clock boundary with different input/cache context, not an overhead subtraction.
