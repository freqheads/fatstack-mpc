from pathlib import Path
import json,subprocess
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-045')
cmd=['clang++','-std=c++17','-O1','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(P/'dsp-lab/src/dsp_lab/include'),'-I'+str(get_include()),str(A/'probe.cpp'),str(A/'contracts.cpp'),'-o',str(P/'contracts')]
subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(P/'contracts')],check=True)
r=json.loads((A/'result.json').read_text());r['commands'].extend([cmd,[str(P/'contracts')]])
r['scalar_results'].update(sanitized_records=24,maximum_selected_error=max(x['max_selected_error'] for x in r['cases']),worst_selected_residual_peak_dbfs=max(x['selected_metrics']['residual_peak_dbfs'] for x in r['cases']),worst_selected_residual_rms_dbfs=max(x['selected_metrics']['residual_rms_dbfs'] for x in r['cases']))
r['hashes'].update(contracts=sha256(A/'contracts.cpp'),sanitizer_binary=sha256(P/'contracts'),qualify_recipe=sha256(A/'qualify.py'))
r['method']+=' This reuses044 certificate family but tests distinct2x/4x decision and prospectively frozen eight independent named diagnostic inputs. Stereo score inputs duplicate the mono diagnostic; not independent stereo-channel qualification.'
r['conclusion']='Eight heldout complete records pass the fixed4x engineering screens using the history-aware diagnostic bound. Unconditional2x and current-input-only choices each pass only two;8,867 current-only false-safe frames remain. This is a bounded isolated bound audit, not a cheap certified controller or quality-over1x proof.'
r['limits'].extend(['Constant knee0.7 and output gain4 only; no automation, stereo decorrelation or actual MPC execution.','State-transition/crossfade/history transfer is not implemented; selected outputs come from both precomputed factor records.','24 additional actual native records pass ASAN/UBSAN and observed bound checks; these are contracts, not listening trials.'])
write_json(A/'result.json',r)
print(json.dumps(r['scalar_results']))
