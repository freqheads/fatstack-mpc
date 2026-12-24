"""Fatstack-specific SDK/chunk/schema qualification of the actual integrated binary.

Uses existing native compiler interface and DSP Lab provenance. No clocks.
"""
from pathlib import Path
import json, subprocess
from dsp_lab.provenance import sha256, write_json
A=Path(__file__).resolve().parent
O=Path('/private/tmp/fatstack-r2-079');O.mkdir(exist_ok=True)
cmd=json.loads((A/'commands.json').read_text());cmd[cmd.index('-o')-1]=str(A/'test.cpp')
build=subprocess.run(cmd,capture_output=True,text=True)
if build.returncode: raise RuntimeError(build.stderr)
p=subprocess.run([str(O/'test')],capture_output=True,text=True)
receipt={'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
write_json(A/'receipt.json',receipt)
if p.returncode: raise RuntimeError(p.stderr)
scalar=json.loads(p.stdout)
candidate=Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib')
released=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
write_json(A/'result.json',{
 'worker_id':'079','question':'One integrated CMSIS/LUT/plateau wrapper: actual SDK legacy chunks, factory lineage/trim and17-ID compatibility',
 'kind':'experiment','status':'measured_native_sdk_pass',
 'method':'Dlopen actual integrated and released dylibs; compare SDK schema and complete stereo words at48k/128.70callbacks of synthetic stereo diagnostics include factor/Gain/Mix automation after actual released chunk. Independent nativeSDK adapter tests all7factoryprograms inbothlineages, all7editableparams roundtrip, atomic malformedchunk rejection. No source substitute used for candidate.',
 'commands':[cmd,[str(O/'test')]],'scalar_results':scalar,
 'hashes':{'candidate_binary':sha256(candidate),'released_binary':sha256(released),'test_source':sha256(A/'test.cpp'),'test_binary':sha256(O/'test'),'input_bytes':sha256(O/'input.bin'),'recipe':sha256(Path(__file__)),'candidate_wrapper':sha256(candidate.parent/'src/Fatstack.cpp')},
 'candidate_path':str(candidate),
 'conclusion':'Actual integrated binary preserves tested legacy chunk automation exactly and schema/trim/state contracts. Factory selection intentionally retains loaded graph lineage; this reproduces existing policy rather than settling product policy.',
 'limits':['Native AppleARM64 SDK only; no actual MPC, listening or CPU timings.','Legacy automation exact cohort is17920Floatwords, not universal project compatibility.','Factory graph lineage retained; whether selecting factory should opt legacy instance into adaptive remains a product decision.','No ceiling-decrease handover fidelity assessment; immediate switch discontinuity remains unqualified.','UI-only popup values may reset during lifecycle and were excluded from7editableparameterroundtrip; schema stillchecksall17.','Older releases strip FSAC marker; no backward-resave preservation claim.','No new reusable mechanism introduced: thin Fatstack ABI/state assertions useexisting SDK; provenance usesDSP Lab.']})
print(json.dumps(scalar))
