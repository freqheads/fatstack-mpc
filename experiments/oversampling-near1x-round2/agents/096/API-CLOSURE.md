# Selected uniform consumer closure

Fresh reconstruction uses shared include baseline from resources.json, then only
header sections from 023,038,043,041 and coordinator plateau/uniform patches.
001 duplicates 023's FirF32 addition;037 duplicates043's reduced-tanh addition.
Those alternatives are not applied and no rejection is interpreted as success.

The wrapper uses CmsisFirF32 (state-owned float filtering and guarded compatible
signal-state copy), FirF32, CubicTanhLut with explicit plateau policy,
softClipReducedBlockPolicy<true>, and baseline runtime FIR/filter/smoothing/
dynamics headers. Compiler dependency output resolves ten distinct DSP Lab
headers, all within the newly reconstructed private include tree. The recorded
build removes every other DSP Lab include root; CMSIS headers/objects and SDK
remain read-only external build dependencies.

The current uniform consumer does not request056 resetStateIfZero or065
primeHistory. Their known conflicting reset context is not reconciled here.
This result does not certify the union of every proposal; adding either requires
an explicit selected consumer and corresponding state metadata tests.

Existing API contract documents remain in their original retained proposal
patches. This bounded reconstruction adds no new generic algorithm or API.
Full maintained API indexing, package/wheel qualification and immutable public
pin remain promotion tasks. The complete SDK test runs actual state/chunk/
ceiling dispatch (21 assertions); it does not render a fresh quality corpus.

Reproduce using the campaign Python interpreter and agents/096/run.py from a
fresh /private/tmp/fatstack-r2-096 directory. Dense artifacts remain private.
