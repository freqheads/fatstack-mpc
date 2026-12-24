# Restore-order audit

This extends worker 059 rather than repeating its factory-bank enumeration or claiming a DSP algorithm. The actual private BALANCED `FatstackSkin`, SDK `AEffect` dispatcher and deferred reset path pass 192 fresh-instance orderings: six permutations of factory selection, chunk restoration and parameter automation; two lineages; four factors; MPCP versions 1 and 2; and chunk indexes 0 and 1. Each final state is applied by a real 128-frame silent `processReplacing` call rather than a direct reset call.

Factory selection retains the Output trim in effect at that point and selects its frozen 1x value. Chunk loading restores saved Output and explicit factor; later automation wins. Both lineage states survive factory selection and automation. All 333 strictly truncated prefixes of a generated valid chunk are rejected without changes to any of the 17 parameter values, staged/active lineage or program index. There are 9,159 assertions and zero failures in this bounded run.

The plugin declares `effFlagsProgramChunks`. The SDK uses the same chunk serialization/load branch for index 0 and index 1; native success does not establish the MPC host's actual bank/preset behavior. SDK header comments specify UI-thread state writes and staged extra state, followed by reset before the next audio block. This test validates sequential deferred-reset behavior only. It does not validate concurrent callbacks, project I/O, clone/export paths or real device lifecycle.

A deliberate negative control bypasses the custom dispatcher: the raw SDK loader writes the first valid parameter and then returns false upon later truncation. The custom framing validator is therefore necessary for the tested atomic rejection. This does not establish semantic validation for duplicate IDs, nonfinite values or arbitrary otherwise well-framed controls.

Another control restores only the oversampling parameter on a fresh instance and confirms adaptive lineage remains. Parameter-only data contains no legacy lineage signal. No extra toggle or inferred migration is proposed. Existing 44.1 kHz partition failures are unaffected; no hardware, CPU, hearing or fidelity conclusion follows.

Run `python3 experiments/oversampling-fidelity-round3/agents/060/run.py` from the repository. Source and scalar results are retained here; the disposable executable and logs are under `/private/tmp/fatstack-r3-060`. No production, SDK, DSP Lab, pins or prior records were edited. This plugin-specific audit needs no new generic DSP API.
