"""Task089 thin audit of existing Fatstack CLI; no benchmark commands execute."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT/'experiments/oversampling-near1x-round2/coordinator/cpu.py'
OUT = Path('/private/tmp/fatstack-r2-089')
spec = importlib.util.spec_from_file_location('existing_cpu', RUNNER)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
current = Path('/private/tmp/fatstack-stable-island-final')
released = Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
commands=[]
def call(args):
    command=[sys.executable, str(RUNNER), *args]
    p=subprocess.run(command,capture_output=True,text=True)
    commands.append({'command':command,'returncode':p.returncode,'stderr':p.stderr[-3000:]})
    return p.returncode

ok=OUT/'identity'
args=['--candidate',f'fixed={current}/island.dylib','--quality-only','--output',str(ok),'--workloads','busy_transients','--blocks','128','511','--ceilings','1x','2x','4x','8x']
assert call(args)==0
quality=json.loads((ok/'quality.json').read_text())
bad=OUT/'bad-library'
negative=['--candidate','invalid=/bin/ls','--quality-only','--output',str(bad),'--workloads','busy_transients','--blocks','128']
assert call(negative)!=0
failure_hash=sha256(bad/'FAILURE.json')
assert call(negative)!=0
assert failure_hash==sha256(bad/'FAILURE.json')
assert call(['--candidate',f'fixed={current}/island.dylib','--output',str(OUT/'must-not-run')])!=0
# Preparation only: construct direct same-input baseline commands using actual adapter.
prepared=[]
import hashlib
for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'):
    x, controls=m.fatstack_workload(workload,48000)
    for block in (128,511):
        for factor in ('released1x','1x','2x','4x','8x'):
            binary=released if factor=='released1x' else current/'island.dylib'
            command=m.study.command(SimpleNamespace(output=current,plugin=binary),'benchmark',48000,block,controls,'1x' if factor=='released1x' else factor,False,len(x),math.ceil(len(x)/block))
            prepared.append({'workload':workload,'block':block,'baseline':factor,'controls':controls,'frames':len(x),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'command_NOT_executed':command})
write_json(OUT/'baseline-commands.json',prepared)
plan=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/tournament-plan.json').read_text())
result={'worker_id':'089','question':'Prepare native full-callback released1x/current fixed1/2/4/8 direct comparisons','kind':'audit','status':'validated_adapter_CPU_pending','method':'Existing CPU CLI quality-only identity and actual invalid-library/stale-output/quiet-guard negative controls; existing ABI builds baseline command matrix, never executes benchmark','commands':commands,'source_hashes':{'runner':sha256(RUNNER),'fixture':sha256(Path(m.recipe.__file__)),'audit':sha256(Path(__file__)),'frozen_plan':sha256(ROOT/'experiments/oversampling-near1x-round2/coordinator/tournament-plan.json')},'binary_hashes':quality['binaries'],'scalarresults':{'identity_cases':len(quality['cases']),'identity_metrics':[c['metrics'] for c in quality['cases']],'negative_failure':json.loads((bad/'FAILURE.json').read_text()),'failure_receipt_preserved':True,'baseline_commands_prepared':len(prepared),'timing_calls_executed':0,'frozen_tournament_baselines':plan['baselines']},'conclusion':'Full-callback render adapter valid; guards reject actual invalid library, stale output and unscheduled CPU. Runner supports all five requested baselines, but frozen tournament plan requests released1x only: fixed1/2/4/8 remain pending final explicit comparison runs.','limits':['Native macOS complete cold synthetic stereo renders only; not hardware/listening evidence.','Identity validates wiring, not independent fidelity.','No CPU observations collected; all prepared benchmark argv are unexecuted.','No changed DSP candidate; no generic infrastructure added.'],'runnable_candidate_path':None,'prepared_commands':str(OUT/'baseline-commands.json'),'prepared_commands_sha256':sha256(OUT/'baseline-commands.json')}
write_json(Path(__file__).with_name('result.json'),result)
print(json.dumps({'identity_cases':len(quality['cases']),'baseline_commands':len(prepared),'timings':0}))
