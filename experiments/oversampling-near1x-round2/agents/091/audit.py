"""Fatstack callback adapter evidence audit; no clocks or DSP changes."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[4]
CAMPAIGN = ROOT/'experiments/oversampling-near1x-round2'
OWN = Path(__file__).resolve().parent
TMP = Path('/private/tmp/fatstack-r2-091')
ADAPTER = CAMPAIGN/'coordinator/callback_candidates.py'
original_path = CAMPAIGN/'coordinator/results/callback-untimed.json'
replay_path = TMP/'replay/summary.json'
original = json.loads(original_path.read_text())
replay = json.loads(replay_path.read_text())
cases = {}
for name, row in replay['cases'].items():
    previous = original['cases'][name]
    raw = Path(row['raw_path'])
    rows = [json.loads(line) for line in raw.read_text().splitlines()]
    binary = Path(row['command'][1])
    assert row['trace']['timings_run'] is False
    assert len(rows) == 1500
    assert all(r['wall_seconds'] == r['cpu_seconds'] == 0 for r in rows)
    assert sha256(raw) == row['raw_sha256']
    assert sha256(binary) == row['binary_sha256'] == previous['binary_sha256']
    assert row['output_sha256'] == previous['output_sha256']
    assert row['raw_sha256'] == previous['raw_sha256']
    score = row['measured_window_vs_fixed8']
    cases[name] = {k: row[k] for k in ('binary_sha256','output_sha256','raw_path','raw_sha256','trace','replay_callbacks','observed_replay_frames')}
    cases[name].update(exact_replay_output_hash=True, exact_replay_raw_hash=True,
        fixed8_unequal_float_words=score['unequal_float_words'], fixed8_engineering_screen_pass=score['screen_pass'],
        fixed8_residual_rms_dbfs=score['residual_rms_dbfs'])
controls=[]
for label, args in [('no_quiet_window',['--output',str(TMP/'forbidden-timing')]),
                    ('stale_output',['--untimed','--output',str(TMP/'replay')])]:
    command=[sys.executable,str(ADAPTER),*args]
    proc=subprocess.run(command,capture_output=True,text=True)
    assert proc.returncode == 2
    controls.append({'case':label,'command':command,'returncode':proc.returncode,'stderr':proc.stderr})
spec=importlib.util.spec_from_file_location('existing_callback_adapter',ADAPTER)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
x,controls_values=mod.recipe.workload('quiet_bass',48000);x[30000:42000]*=100
input_path=TMP/'input.f32';x.tofile(input_path)
negative_path=CAMPAIGN/'coordinator/results/cpu-negative-control.json'
result={
 'worker_id':'091','question':'Observed callback-tail and exact warmed-output adapter for new nonlinear kernels with raw events local and hashed',
 'kind':'replication','status':'untimed_exact_replay_validated_timing_pending',
 'method':'Reuse coordinator callback adapter and existing worker081 full-wrapper host, DSP Lab workspace/provenance/metrics. Re-execute the identical untimed cyclic warm schedule and compare complete output/raw-event hashes to the actual prior untimed record; no fitted gain, offset, normalization, or exclusions.',
 'commands':[[sys.executable,str(ADAPTER),'--untimed','--callbacks','1500','--output',str(TMP/'replay')],[sys.executable,str(Path(__file__))]],
 'source_hashes':{str(p):sha256(p) for p in [ADAPTER,ROOT/'experiments/adaptive-ceiling-swarm/agents/081/test.cpp',original_path,replay_path,negative_path]},
 'host_binary_sha256':replay['host_sha256'],'input':{'path':str(input_path),'sha256':sha256(input_path),'frames':len(x),'rate':48000,'block':128,'controls':controls_values},
 'scalarresults':{'libraries':6,'callbacks_per_library':1500,'output_frames_per_library':191898,'exact_self_replays':6,'adaptive_fixed8_exact_matches':0,'adaptive_fixed8_screen_passes':4,'clocks_invoked':False},
 'cases':cases,'actual_negative_controls':controls,
 'reused_adjacent_runner_negative_control':{'path':str(negative_path),'sha256':sha256(negative_path),'scope':'CPU quality runner only; actual prior bad-library failure and stale-output receipt, not a callback-runner structured failure claim'},
 'runnable_candidate_path':str(ADAPTER),
 'pending_timings':{'owner':'root coordinator','command':[sys.executable,str(ADAPTER),'--quiet-window-confirmed','--callbacks','1500','--output','FRESH_LOCAL_DIRECTORY'],'status':'NOT RUN; forbidden until coordinated quiet window'},
 'conclusion':'All six full-wrapper outputs and raw callback event streams repeat exactly against their own frozen untimed record. Four adaptive candidates pass fixed8 engineering screens but differ at Float-word level. Adapter is ready for coordinator-owned observed wall/CPU callback distributions.',
 'limits':['Native Apple ARM64 macOS, not actual MPC.','Warmup is 1753 callbacks (three full clips plus64); output begins at cursor8192 and contains1500 callbacks/191898 frames. Warmup samples are not retained; this is not cold-start quality validation.','No callback timing distribution, speed, deadline or near1x claim. Observed tails after timing will not be worst-case guarantees.','One serial pass per library is not paired comparative CPU evidence.','Counters omit concurrent fade paths; replay counts are incomplete total-work accounting.','Fixed1 is a cost baseline and fails fixed8 screen as expected.','Temporary binary availability and hashes do not prove complete transitive compiler/header provenance.','No new kernels, SDK/source changes, device execution, listening qualification or production promotion.']}
write_json(OWN/'result.json',result)
print(json.dumps(result['scalarresults']))
