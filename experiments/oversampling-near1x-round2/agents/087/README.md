# Default compiled-out regression

Native Apple ARM64 full-wrapper replication: current production passes 64 cases / 2,097,152 exact Float words against frozen released native. All 67 production skin/content/plugin-schema files match frozen release hashes. The 4 rates, 4 blocks and 4 initial factors include contract-host automation, state/rate/block changes, resets and nonfinite inputs. No fitting or sample exclusion.

Actual failure retained: both private `bounded-proxy` and `uniform-clip` integrated full-wrapper stages fail to compile without `FATSTACK_LIMITER_ISLAND`. Experimental `commonCore`/`island` declarations are conditional, but lifecycle/reset/render references are not. Production is unaffected. These candidates cannot satisfy compiled-out compatibility until root-owned guard fixes and a fresh rerun. No source fixes were applied.

Reproduce from repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/087/run.py
```

Commands, source/binary/input/resource hashes and compiler errors are in result.json. Libraries and private copied stages remain in /private/tmp/fatstack-r2-087. Frozen resources are read-only inputs. No CPU timings, hardware, listening, SDK mutation, Git operation, pin change or deployment. Macro-enabled quality is outside this check.
